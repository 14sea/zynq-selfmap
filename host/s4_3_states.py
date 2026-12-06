#!/usr/bin/env python3
"""S4.3: what a run of stage 10 is given — docs/s4_plan.md, sections 31 and 32.

    s4_3_states.py                 prints the runs of both parts: the frame, the word, the cells, and how large each result is

The design is s2a, as in S4.1 and S4.2 (host/s4_1_states.py, whose functions are used here and not changed): a LUT
RAM of 64 x 4 bits behind an address and a data register, four shift registers, a counter, and the design's own
count of the writes user logic made.

**The question** is S4.2's, asked of every cell: is each bit S2.3 located the cell — set by a write and cleared by a
write, as the design reads it, with no write by user logic?

**The runs of a part**, by a rule fixed before anything was built (section 31), worked out here from the stored map
and the census and from nothing else — no address, word or bit is written in this program:

  * the frames in which the map has cells, in the order of their addresses;
  * in a frame, the words in which it has cells, the lower first;
  * in a word, the cells in the order of their numbers (cell = 64 x memory + address in the RAM).

A run is one word of one frame: every cell the map has there is turned over by a write and turned back by a second,
one after the other.

**The parts** are the two kinds of S4.2: `up` — the RAM as the bitstream loaded it, every cell from zero to one and
back, no write by user logic; `down` — every cell set to one through the design first, every cell from one to zero
and back.

**A run** has three states. "The readings" are S4.1's: the RAM at all 64 addresses, the shift registers' outputs at
all 32 and the count of writes, each held by the prober to what it must be (A_EXPECT), and the counter twice.

  * *before*: the readings, the frames, the readings.
  * *the cells*: the readings; then for each cell of the run but the last — a write that turns its bit over, the
    readings held to the RAM with that one cell changed, a write that turns the same bit over again, the readings
    held to the RAM as it was; then the last cell — the write, the readings with that cell changed, **the frames,
    read while that cell is turned over**, the readings again.
  * *after*: the readings, the last cell still changed; the write that turns it back; the readings; the frames; the
    readings.

**The block** is the tightest that lets the run do that: one address that may be written; one place — that address,
the run's word, and a mask of those bits of the word that the map has as cells; the write list — each cell's flip
twice, in the rule's order.

**The list of reads**: the column of the RAM and the column of the shift registers' places, as in S4.1. Where the
address the census has after the frame written lies in neither — the frame is the last of its column — the column
in which that address lies is read as well: the second frame of such a write is a frame of that column, sent as
read (section 31, "The frame at 0x00401223"; which frame that is comes from the census, not from here)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
from s4_1_states import A_EXPECT, A_MARK, A_READ, A_WRITE, DOWN, MARK_END, MARK_FRAMES, UP  # noqa: E402,F401

PARTS = (UP, DOWN)                                     # part 1 and part 2
LETTER = {UP: "u", DOWN: "d"}                          # in the name of a set: s4_3u0 is run 0 of part 1
STATES = ("before", "the cells", "after")
S2_2 = ROOT / "evidence" / "s2_2_17A6_2026-11-22"      # the stored runs of S2.2: what a frame with no cell of the design held under s2a


def set_name(kind: str, run: int) -> str:
    if kind not in PARTS or isinstance(run, bool) or not isinstance(run, int) or run < 0:
        raise ValueError(f"no run {run!r} of a part {kind!r}")
    return f"s4_3{LETTER[kind]}{run}"


def the_ram(kind: str) -> list[int]:
    """What the RAM holds before any cell of a run is turned over."""
    if kind not in PARTS:
        raise ValueError(f"S4.3 has no part of the kind {kind!r}")
    return st9.base() if kind == UP else [2 ** st9.MEMORIES - 1] * st9.DEPTH


def runs(census: dict, ram_map: dict) -> list[dict]:
    """The runs of a part, by the rule: for each, the address written, the word of the frame, the cells of that word
    — each with its place, its memory and its address in the RAM — the mask of their bits, the address the census
    has after the one written, and, where that address is in another column than the cells', that column."""
    frames = st.frames_of(ram_map)
    column = st.column_of(census, frames)
    lay = s2_2_shares.layout(census)
    cols = s2_2_shares.columns(lay)
    out: list[dict] = []
    for far in frames:
        there = st.places_in(ram_map, far)                # by the cells' numbers; a map that is none is refused
        after = s2_2_shares.register_after(lay, far, 0)
        if after is None or after == far or after not in lay["block0"]:
            raise ValueError(f"the census has no address of block type 0 after {far:#010x}")
        beyond = None if after in column else next(c for c in cols if after in c)
        for word in sorted({c["word"] for c in there}):
            cells = [dict(c, memory=c["cell"] // st9.DEPTH, ram_address=c["cell"] % st9.DEPTH) for c in there if c["word"] == word]
            out.append({"run": len(out), "address": far, "word": word, "cells": cells, "mask": sum(1 << c["bit"] for c in cells),
                        "next": after, "column_after": beyond})
    return out


def flip_of(cell: dict) -> int:
    return cell["word"] << 8 | cell["bit"]


def states(kind: str, cells: list[dict]) -> list[dict]:
    """The three states of a run, each with what the RAM holds when its frames are read and how many writes are
    made in it."""
    if not cells:
        raise ValueError("a run with no cell")
    ram = the_ram(kind)
    other = st.turned(ram, cells[-1])
    return [{"name": STATES[0], "kind": kind, "ram": ram, "writes": 0},
            {"name": STATES[1], "kind": kind, "ram": other, "writes": 2 * len(cells) - 1},
            {"name": STATES[2], "kind": kind, "ram": ram, "writes": 1}]


def accesses(kind: str, design: dict, cells: list[dict]) -> list[tuple[int, int, int]]:
    """The list of accesses of a run: (kind, address, value) an entry, the marks with address 0. Every set of readings
    is held to what the RAM holds where it stands: the state the part begins with, with the one cell changed whose
    first write stands before it and whose second does not."""
    reg = st9.registers(design)
    srl = st9.srl_words(design)
    ram = the_ram(kind)
    made = 0
    out: list[tuple[int, int, int]] = []

    def readings(held: list[int]) -> None:
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_EXPECT, reg["RAM_DATA"], held[a]))
        for a in range(st9.SRL_DEPTH):
            out.append((A_WRITE, reg["SRL_ADDR"], a))
            out.append((A_EXPECT, reg["SRL_DATA"], srl[a]))
        out.append((A_EXPECT, reg["WRITES"], made))       # the low half: writes to the RAM by user logic; the high half: shifts, none
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    if not cells:
        raise ValueError("a run with no cell")
    if kind == DOWN:                                      # the RAM set through the design, every address, before anything is read
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_WRITE, reg["RAM_DATA"], ram[a]))
            made += 1
    last = len(cells) - 1
    other = st.turned(ram, cells[last])
    # before
    readings(ram)
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(ram)
    out.append((A_MARK, 0, MARK_END))
    # the cells: all but the last turned over and back; the last turned over, and the frames read with it so
    readings(ram)
    for k, cell in enumerate(cells[:last]):
        out.append(st.mark_write(2 * k))
        readings(st.turned(ram, cell))
        out.append(st.mark_write(2 * k + 1))
        readings(ram)
    out.append(st.mark_write(2 * last))
    readings(other)
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(other)
    out.append((A_MARK, 0, MARK_END))
    # after: the last cell turned back
    readings(other)
    out.append(st.mark_write(2 * last + 1))
    readings(ram)
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(ram)
    out.append((A_MARK, 0, MARK_END))
    return out


def reads(census: dict, ram_map: dict, srl_map: dict, run: dict) -> list[tuple[int, int]]:
    """The list of reads of a run: the two columns S4.1's runs read, and the column after the frame written where the
    address after it lies in neither."""
    out = st.reads(UP, census, ram_map, srl_map)
    if run["column_after"] is not None and not any(far <= run["next"] < far + n for far, n in out):
        out = out + s2_2_shares.reads_of(run["column_after"])
    return out


def plan(kind: str, index: int, design: dict, census: dict, ram_map: dict, srl_map: dict) -> dict:
    """Everything run `index` of a part is given and held to: its states, the list of accesses, the list of reads,
    the write block."""
    every = runs(census, ram_map)
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(every):
        raise ValueError(f"a part has {len(every)} runs, 0 to {len(every) - 1}; {index!r} is none of them")
    run = every[index]
    cells, far = run["cells"], run["address"]
    ram = the_ram(kind)
    in_frame, in_frame_set = st.written(kind, ram, ram_map, far)   # `up` writes a frame none of whose cells is set, `down` one all of whose cells are
    entries = accesses(kind, design, cells)
    rd = reads(census, ram_map, srl_map, run)
    log = st9.planned_log(entries, design)
    writes = st.n_writes(entries)
    wlist = [(far, flip_of(c)) for c in cells for _ in range(2)]
    block = st.write_block([far], [(far, run["word"], run["mask"])], wlist)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    run_states = states(kind, cells)
    words = st.result_words(len(run_states), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"kind": kind, "run": index, "runs": len(every), "states": run_states, "reads": rd, "entries": entries, "log": log,
            "may_write": st9.may_write(entries, design), "acc": st9.acc_words(entries, design), "writes": writes,
            "write": {"address": far, "next": run["next"], "word": run["word"], "mask": run["mask"], "cells": in_frame, "cells_set": in_frame_set,
                      "column_after": run["column_after"]},
            "cells": [dict(c, flip=flip_of(c), bit_before=st9.cell(ram, c["cell"]) ^ int(c["inverted"])) for c in cells],
            "write_list": wlist, "wblk": block, "hdr": 64 + st.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * st.REGS + len(run_states) * len(rd) + st.WRITE_RECORDS * writes, "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(st.DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    ram_map, srl_map = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())
    for kind in PARTS:
        for run in runs(census, ram_map):
            p = plan(kind, run["run"], design, census, ram_map, srl_map)
            cells = [c["cell"] for c in p["cells"]]
            print(f"{set_name(kind, run['run'])}: {p['write']['address']:#010x} word {p['write']['word']}, {len(cells)} cells ({cells[0]} to {cells[-1]}), "
                  f"{p['writes']} writes, {p['write']['next']:#010x} after it" + (" — in the column after" if p["write"]["column_after"] else "")
                  + f"; {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, {p['records']} records, "
                  f"result {p['result_words']} words ({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
