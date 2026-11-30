#!/usr/bin/env python3
"""S3.2: what a run of the search asks of the probe design s3a, and what it reads — docs/s3_plan.md, section 26.

    s3_2_states.py                 prints the states, the list of accesses of a run, and the shares

The design is S3.1's (pl/s3a/design.json): eight flip-flops, the probes, behind PROBES; a counter that stands while
STOP is set; a write of CAPTURE is one pulse on the capture primitive; COUNTS counts the loads and the pulses.

**A run** is of stage 9 (prober/sm.h): a list of reads and a list of accesses, both the host's. The list of reads is
one share of the census's addresses of block type 0, whole columns, as S2.2 cut them (s2_2_shares) — as many reads as
the result area holds seven times over. The list of accesses is seven states:

  * State 0, as loaded, no capture: S3.1's, entry for entry. The probes must read their initial values, COUNTS zero;
    the counter is read twice, stopped, read twice. — the frames — The counter is read; the probes must read the same.
  * States 1 to 6, a capture each: the probes all zero, all zero, all one, all one, all zero, all zero. PROBES is
    written and must read what was written. The counter is read. CAPTURE is written. PROBES must read the same; the
    counter is read; COUNTS must read s loads and s pulses in state s. — the frames — PROBES must read the same; the
    counter is read.
  * At the end of state 6: STOP is written 0, and the counter is read twice.

So every frame of the share is read seven times: once as loaded, and after each of six captures — each of the three
levels captured twice, so that a bit that differs between the two captures of one level is known for restless.

**Two rules the list is held to** (`held_to_the_rules`; docs/s3_plan.md, section 21), because a capture takes every
flip-flop of the design and not the probes alone:

  * PROBES is written before every capture — also the second of a level, with the same word. The design's count of
    loads is then odd at the first capture of a level and even at the second: every bit of it that changes at all
    changes between two captures of one level, and is restless. Written once a level, its lowest bit would follow the
    levels inverted, a ninth bit that follows.
  * The last read before a capture is of the counter, with the stop set: the design keeps the last word read, and
    this one is the same at every capture of the run.

Nothing here says where a flip-flop lies in configuration memory, and nothing is computed from an address but which
column of the census it lies in (s2_2_shares)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s3_1_states as st31  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES, RESULT_MAX_WORDS  # noqa: E402,F401
from s3_1_states import CAPTURE_WORD, DESIGN, PROBES, initial, registers  # noqa: E402,F401

LEVELS = (0, 1, 0)                                     # what every probe holds at the captures: all zero, all one, all zero
CAPTURES_A_LEVEL = 2                                   # each level is captured twice
MAX_STATES = 80                                        # what the stage takes (prober/sm.h)
KIND = "find"                                          # the one kind of run the step has: a share of block type 0


def states(design: dict) -> list[dict]:
    """The seven states: what the probes hold in each, whether a capture is made in it, and of which level it is."""
    every = (1 << PROBES) - 1
    out = [{"name": "as loaded", "probes": initial(design), "capture": False, "level": None, "which": None}]
    for which, level in enumerate(LEVELS):
        for n in range(CAPTURES_A_LEVEL):
            out.append({"name": f"all {'one' if level else 'zero'}{' again' if which == 2 else ''}, capture {n + 1}", "probes": every if level else 0,
                        "capture": True, "level": level, "which": which})
    return out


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


def held_to_the_rules(e: list[tuple[int, int, int]], design: dict) -> None:
    """The two rules a list of this step keeps, asked of the list itself and not of how it was made. A list that
    breaks one is refused: its captures could not be read as the step reads them."""
    reg = registers(design)
    loaded = stop = False
    last_read = None
    captures = 0
    for kind, addr, value in e:
        if kind == A_MARK:
            continue
        if kind == A_WRITE and addr == reg["PROBES"]:
            loaded = True
        elif kind == A_WRITE and addr == reg["STOP"]:
            stop = bool(value & 1)
        elif kind == A_WRITE and addr == reg["CAPTURE"]:
            captures += 1
            if not loaded:
                raise ValueError(f"capture {captures} is made with no write of PROBES since the capture before it: the count of loads would follow the levels")
            if last_read != reg["COUNT"] or not stop:
                raise ValueError(f"the last read before capture {captures} is not of the stopped counter: the design keeps the last word read")
            loaded = False
        elif kind in (A_READ, A_EXPECT):
            last_read = addr


def reads_a_run(design: dict) -> int:
    """How many reads a run's list has at most: as many as leave the result — the header, the log of the run's
    accesses, and a record for every read in every state — inside its area; and no more than a list holds."""
    n_states, n_log = len(states(design)), len(st9.planned_log(entries(design), design))
    most = s2_2_shares.LIST_MAX
    while most and st9.result_words(n_states, most, n_log) > RESULT_MAX_WORDS:
        most -= 1
    if not most:
        raise ValueError("the result area does not hold one read in every state")
    return most


def shares(census: dict, design: dict) -> list[list[tuple[int, int]]]:
    """The shares of the census's addresses of block type 0, a run for each: whole columns, in the census's order, as
    many as a run's list may hold. A test gives its made-up device, which is small, fewer reads a run
    ("reads_a_run")."""
    if not isinstance(design, dict):
        raise ValueError("the design's record is no record: the shares cannot be made")
    return s2_2_shares.shares(census, design.get("reads_a_run", reads_a_run(design)))


def plan(kind: str, share: int | None, design: dict, census: dict, candidates: dict | None = None) -> dict:
    """Everything a run is given and held to: its states, the list of accesses, the list of reads. (`candidates`: the
    run script's way of calling a plan; this step is built on no step before it and takes none.)"""
    if kind != KIND:
        raise ValueError(f"no run of the kind {kind!r}: a run of S3.2 is of one share of block type 0")
    every = shares(census, design)
    if share is None or not 0 <= share < len(every):
        raise ValueError(f"a run of S3.2 is of one share of {len(every)}: which?")
    its_states, reads = states(design), every[share]
    if len(its_states) > MAX_STATES:
        raise ValueError(f"{len(its_states)} states; the stage takes {MAX_STATES}")
    if len(reads) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(reads)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    e = entries(design)
    held_to_the_rules(e, design)
    if st9.may_write(e, design) != st31.may_write(design):
        raise ValueError("the list writes other registers than the three a run of this design writes")
    log = st9.planned_log(e, design)
    words = st9.result_words(len(its_states), len(reads), len(log))
    if words > RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {RESULT_MAX_WORDS}")
    return {"kind": kind, "share": share, "states": its_states, "reads": reads, "entries": e, "log": log,
            "may_write": st31.may_write(design), "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    every = shares(census, design)
    p = plan(KIND, 0, design, census)
    names = {v: k for k, v in registers(design).items()}
    kinds = {A_READ: "read", A_WRITE: "write", A_EXPECT: "must read", A_MARK: "mark"}
    print(f"{len(p['states'])} states, {len(p['entries'])} entries, {len(p['log'])} accesses with the prober's own, may write {p['may_write']:#010x}; "
          f"at most {reads_a_run(design)} reads a run")
    for s in p["states"]:
        print(f"  state: {s['name']:28s} probes {s['probes']:#04x}{'  capture' if s['capture'] else ''}")
    for kind, addr, value in p["entries"]:
        print(f"  {kinds[kind]:9s} {'the frames' if kind == A_MARK and value == MARK_FRAMES else 'end of the state' if kind == A_MARK else names[addr]:16s}"
              + ("" if kind in (A_READ, A_MARK) else f" {value:#010x}"))
    print(f"{len(every)} shares of {sum(n for share in every for _, n in share)} addresses:")
    for k, share in enumerate(every):
        words = st9.result_words(len(p["states"]), len(share), len(p["log"]))
        print(f"  share {k:2d}: {len(share):3d} reads, {sum(n for _, n in share):3d} addresses, {share[0][0]:#010x} .. {share[-1][0] + share[-1][1] - 1:#010x}; a result of {words} words")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
