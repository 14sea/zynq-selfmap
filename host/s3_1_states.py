#!/usr/bin/env python3
"""S3.1: what the capture run asks of the probe design s3a, entry by entry — docs/s3_plan.md, section 17.

    s3_1_states.py                 prints the list of accesses of the capture run, and how large its result is

The design (pl/s3a/design.json): eight flip-flops, the probes, behind PROBES; a counter that stands while STOP is set;
a write of CAPTURE is one pulse on the capture primitive; COUNTS counts the loads of the probes and the pulses.

**The run** is of stage 9 (prober/sm.h), the stage of S2.3: a list of reads and a list of accesses, both the host's.
The list of reads is one read: the reference frame. The list of accesses is five states.

  * State 0, as loaded, no capture. The probes must read their initial values. COUNTS must read zero. The counter is
    read twice. STOP is written 1 and must read 1. The counter is read twice. — the frame — The counter is read; the
    probes must read their initial values.
  * States 1 to 4, a capture each, the probes at the four contents of CAPTURED. PROBES is written and must read what
    was written. The counter is read. CAPTURE is written. PROBES must read the same. The counter is read. COUNTS must
    read s loads and s pulses in state s. — the frame — PROBES must read the same; the counter is read.
  * At the end of state 4: STOP is written 0, and the counter is read twice.

"Must read" is an entry the prober itself holds the reading to (A_EXPECT): the first reading that is not so ends the
run, and nothing more is accessed — no capture is asked for unless everything before it read as it must. What the
counter read is recorded (A_READ); whether it ran and stood is the judge's to say, from the log.

Nothing here says where a flip-flop lies in configuration memory, and nothing is computed from an address."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_states as st9  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402,F401

DESIGN = ROOT / "pl" / "s3a" / "design.json"
PROBES = 8
CAPTURED = (0x00, 0xFF, 0xA5, 0x5A)                    # what the probes hold at the four captures, in order
CAPTURE_WORD = 1                                       # what is written to CAPTURE; the design takes any word
REGISTERS = ("ID", "SCRATCH", "COUNT", "STOP", "PROBES", "NONE", "CAPTURE", "COUNTS")
WRITTEN = ("STOP", "PROBES", "CAPTURE")                # the registers a run of S3.1 writes, and no other


def registers(design: dict) -> dict:
    """The design's registers by name, as addresses: from the design's own record. A record that is not of a design
    with these eight registers is refused."""
    if (not isinstance(design, dict) or not isinstance(design.get("base"), str) or not isinstance(design.get("registers"), dict)
            or any(not isinstance(r, dict) or not isinstance(r.get("offset"), str) for r in design["registers"].values())):
        raise ValueError("the design's record does not give a base and registers with an offset each")
    reg = st9.registers(design)
    if tuple(reg) != REGISTERS:
        raise ValueError(f"the design's registers are {tuple(reg)}, not {REGISTERS}")
    return reg


def initial(design: dict) -> int:
    """What the eight probes hold after configuration: bit k the initial value of probe k."""
    probes = design.get("probes") if isinstance(design, dict) else None
    cells = probes.get("cells") if isinstance(probes, dict) else None
    # a number, 0 or 1, and not `true`, which a record may say and which is no initial value
    if (not isinstance(cells, dict) or probes.get("count") != PROBES or sorted(cells) != [str(k) for k in range(PROBES)]
            or any(not isinstance(c, dict) or type(c.get("init")) is not int or c["init"] not in (0, 1) for c in cells.values())):
        raise ValueError("the design's record does not give eight probes one initial value each")
    word = sum(cells[str(k)]["init"] << k for k in range(PROBES))
    if not isinstance(probes.get("init"), str) or word != int(probes["init"], 16):
        raise ValueError("the initial values of the eight probes do not make up the word the design's record gives")
    return word


def states(design: dict) -> list[dict]:
    """The five states: what the probes hold in each, and whether a capture is made in it."""
    return [{"name": "as loaded", "probes": initial(design), "capture": False}] + [{"name": f"captured at {p:02x}", "probes": p, "capture": True} for p in CAPTURED]


def entries(design: dict) -> list[tuple[int, int, int]]:
    """The list of accesses: (kind, address, value), a mark with address zero. Made here and by nothing else."""
    reg = registers(design)
    every = states(design)
    if len({s["probes"] for s in every}) != len(every):
        raise ValueError("two states hold the same in the probes: a capture of one could not be told from the other")
    out: list[tuple[int, int, int]] = []
    for s, state in enumerate(every):
        p = state["probes"]
        if not state["capture"]:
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


def reads(ref: int) -> list[tuple[int, int]]:
    """The list of reads: the reference frame, one frame."""
    return [(ref, 1)]


def may_write(design: dict) -> int:
    """The registers the run may write, one bit for each offset: the three it writes."""
    reg, at = registers(design), int(design["base"], 16)
    return sum(1 << (reg[name] - at) for name in WRITTEN)


def plan(design: dict, ref: int) -> dict:
    """Everything the set of the capture run is made from."""
    e = entries(design)
    if st9.may_write(e, design) != may_write(design):
        raise ValueError("the list writes other registers than the three a run of S3.1 writes")
    log = st9.planned_log(e, design)
    return {"states": states(design), "entries": e, "reads": reads(ref), "may_write": may_write(design), "log": log,
            "acc": st9.acc_words(e, design), "hdr": 64 + st9.FIXED_BLOCK + 2 * len(log)}


def main(argv: list[str]) -> int:
    design = json.loads(DESIGN.read_text())
    p = plan(design, 0)
    names = {v: k for k, v in registers(design).items()}
    kinds = {A_READ: "read", A_WRITE: "write", A_EXPECT: "must read", A_MARK: "mark"}
    print(f"{len(p['states'])} states, {len(p['entries'])} entries, {len(p['log'])} accesses with the prober's own, may write {p['may_write']:#010x}; the records begin at word {p['hdr']}")
    for kind, addr, value in p["entries"]:
        print(f"  {kinds[kind]:9s} {'the frame' if kind == A_MARK and value == MARK_FRAMES else 'end of the state' if kind == A_MARK else names[addr]:16s}"
              + ("" if kind in (A_READ, A_MARK) else f" {value:#010x}"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
