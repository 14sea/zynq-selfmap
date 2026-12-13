#!/usr/bin/env python3
"""S4.4e, round 2, the part on the second frame: what its one run of stage 10 is given — docs/s4_plan.md, sections
68 and 69.

    s4_4es_states.py               prints the run: the two addresses, the cell, the four writes, and how large the result is

A write's stream carries two frames: the frame at the address written and the frame the device has after it. Every
stream of S4 so far sent the second as it was read a moment before, and such a stream reads the same afterwards
whether its second frame was written or not. **This run sends a second frame that is not the frame read: one bit of
it turned over, at a cell of the design's RAM** — a place of which S4.3 has shown that a write is kept and that the
design reads it, when it is sent as a first frame.

The design is s2a, loaded anew: the RAM as loaded, every cell zero; nothing shifted, nothing written through the
design. **The four writes**, each in a state of its own after the state `before`:

  0. *the question*: a stream at the first frame with cells of the RAM — sent as read — whose second frame, the
     frame after it, has **one cell turned over**;
  1. *again*: the same stream made again from what is then read, the same bit turned over. If write 0 was kept this
     is the write back; if not, the question a second time;
  2. *the check*: a stream at the frame after — the same cell, now in the first frame of its stream — turned over:
     what S4.3 did;
  3. *back*: the same again, which turns it back.

**The cell** by S4.2's rule (`s4_1_states.the_cell`, the run `up`) applied to the frame after the first: of the cells
the stored map has in that frame, the one with the lowest number. No address, word or bit is written here.

**A state** is: the readings; the write; the readings; the frames; the readings — and `before` has no write. "The
readings" are the RAM at all 64 addresses; the shift registers' outputs at all 32, held to what the design loads; the
count, held to no write by user logic and no shift; the counter twice. **Before the first write the RAM is held to
what the design loads (A_EXPECT); from the first write on every reading of it is recorded and held to nothing
(A_READ)**: what the design reads then is the answer, and the judge names it.

**The block** is of the second form (host/s4_block2.py): the two addresses; a place of the first whose one bit — the
cell's, in the second frame — may be flipped, and the same place as one whose bit may be named; a place of the second
address whose one bit, the cell's in its own frame, may be flipped. Writes 0 and 1 name the bit they turn over, so
that a reading C that has it as it was does not end the run; writes 2 and 3 name nothing, and are held in every bit.

**The list of reads**: the column of the RAM and the column of the shift registers' places, as in S4.1.

Nothing is computed from an address but which column of the census it lies in and which address the census has next."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_block2 as b2  # noqa: E402
from s4_1_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES, UP  # noqa: E402,F401

SET = "s4_4es"
BEFORE, QUESTION, AGAIN, CHECK, BACK = "before", "the question", "again", "the check", "back"
STATES = (BEFORE, QUESTION, AGAIN, CHECK, BACK)
WRITES = len(STATES) - 1
SECOND = (0, 1)                                        # the writes whose flip lies in the second frame of their stream
FIRST = (2, 3)                                         # the writes that turn the same cell over as the first frame of theirs


def frames_of_the_run(census: dict, ram_map: dict) -> tuple[int, int, int]:
    """The address writes 0 and 1 are at, the address the census has after it — where the cell lies, and where writes
    2 and 3 are at — and the address after that, the second frame of those two. All three must be frames in which
    S2.3 found cells of the RAM (docs/s4_plan.md, section 3: only such frames are sent)."""
    first, after = st.target(census, ram_map)             # the first frame with cells, and the next, which has cells too
    frames = st.frames_of(ram_map)
    third = s2_2_shares.register_after(s2_2_shares.layout(census), after, 0)
    if third is None or third in (first, after) or third not in frames:
        raise ValueError(f"the address the census has after {after:#010x} is no frame in which S2.3 found cells of the RAM")
    return first, after, third


def the_cell(census: dict, ram_map: dict) -> dict:
    """The cell the run turns over: S4.2's rule for the run `up`, applied to the frame after the first."""
    _, after, _ = frames_of_the_run(census, ram_map)
    return st.the_cell(UP, ram_map, after)


def states() -> list[dict]:
    """The five states: which write is made in each, and none in the first."""
    return [{"name": name, "write": k - 1 if k else None} for k, name in enumerate(STATES)]


def accesses(design: dict) -> list[tuple[int, int, int]]:
    """The list of accesses: (kind, address, value) an entry, the marks with address 0."""
    reg = st9.registers(design)
    srl = st9.srl_words(design)
    ram = st9.base()
    out: list[tuple[int, int, int]] = []

    def readings(held: bool) -> None:
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_EXPECT, reg["RAM_DATA"], ram[a]) if held else (A_READ, reg["RAM_DATA"], 0))
        for a in range(st9.SRL_DEPTH):
            out.append((A_WRITE, reg["SRL_ADDR"], a))
            out.append((A_EXPECT, reg["SRL_DATA"], srl[a]))
        out.append((A_EXPECT, reg["WRITES"], 0))           # no write of the RAM by user logic, and no shift
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    for state in states():
        written = state["write"] is not None
        readings(not written or state["write"] == 0)       # held up to the first write
        if written:
            out.append(st.mark_write(state["write"]))
            readings(False)
        out.append((A_MARK, 0, MARK_FRAMES))
        readings(not written)
        out.append((A_MARK, 0, MARK_END))
    return out


def plan(design: dict, census: dict, ram_map: dict, srl_map: dict) -> dict:
    """Everything the run is given and held to: its cell, its states, the list of accesses, the list of reads, the
    write block."""
    first, after, third = frames_of_the_run(census, ram_map)
    cell = the_cell(census, ram_map)
    in_second = b2.bit_of(b2.second(cell["word"]), cell["bit"])     # the cell's bit as writes 0 and 1 have it: in the second frame
    in_first = b2.bit_of(cell["word"], cell["bit"])                 # and as writes 2 and 3 have it: in the first
    mask = 1 << cell["bit"]
    wlist = [(first, in_second, (in_second,))] * len(SECOND) + [(after, in_first, ())] * len(FIRST)
    block = b2.write_block([first, after], [(first, b2.second(cell["word"]), mask), (after, cell["word"], mask)],
                           [(first, b2.second(cell["word"]), mask)], wlist)
    entries = accesses(design)
    rd = st.reads(UP, census, ram_map, srl_map)
    log = st9.planned_log(entries, design)
    writes = st.n_writes(entries)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    run = states()
    words = st.result_words(len(run), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"states": run, "reads": rd, "entries": entries, "log": log, "may_write": st9.may_write(entries, design),
            "acc": st9.acc_words(entries, design), "writes": writes,
            "write": {"first": first, "after": after, "third": third, "cell": dict(cell, bit_before=int(cell["inverted"])),
                      "flip_in_the_second_frame": in_second, "flip_in_the_first_frame": in_first},
            "write_list": [(far, flip) for far, flip, _ in wlist], "names": [names for _, _, names in wlist], "wblk": block,
            "hdr": 64 + st.FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * st.REGS + len(run) * len(rd) + st.WRITE_RECORDS * writes,
            "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(st.DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    ram_map, srl_map = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())
    p = plan(design, census, ram_map, srl_map)
    w, c = p["write"], p["write"]["cell"]
    print(f"{SET}: writes 0 and 1 at {w['first']:#010x}, the frame sent as read and {w['after']:#010x} after it with word {c['word']} bit {c['bit']} turned over "
          f"— cell {c['cell']}, memory {c['memory']} at RAM address {c['ram_address']}; writes 2 and 3 at {w['after']:#010x} with the same bit turned over, "
          f"{w['third']:#010x} after it as read; {p['writes']} writes, states {[s['name'] for s in p['states']]}; {len(p['entries'])} entries "
          f"({len(p['log'])} accesses), {len(p['reads'])} reads a state ({sum(n for _, n in p['reads'])} frames), may write {p['may_write']:#010x}, "
          f"{p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes); the block has {len(p['wblk'])} words")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
