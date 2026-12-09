#!/usr/bin/env python3
"""S4.4a and S4.4b: what a run of stage 10 is given — docs/s4_plan.md, sections 49 and 50.

    s4_4_states.py                 prints the runs of both parts: the cells, the writes, the reads, and how large each result is

The design is s2a, as in S4.1 to S4.3 (host/s4_1_states.py, whose functions are used here and not changed). Both
parts write cells of the LUT RAM only — writes of the kind S4.3 made — with the RAM and the shift registers as the
bitstream loaded them and no write by user logic.

**S4.4a, the pass** (`pass`): what else does a write touch. A run reads one share of block type 0 three times —
before, with two cells turned over by writes, and after both are turned back. The two cells, by a rule fixed before
anything was built (section 49): in the first and in the last of the frames in which the stored map has cells of the
RAM, the cell S4.2's rule `up` gives — the one with the lowest number in the frame. By the stored map and the census
the last of those frames is the last of its column, so the second frame of that write's stream is a frame of the
column after.

**The shares** are S2.2's reads — every address of block type 0, whole columns in the census's order, a column in
reads of three frames — cut anew: a run of stage 10 has ten records of registers and five for every write that a run
of S2.2 had not, and three states of one of S2.2's shares no longer fit the result's area. A share here holds as many
reads as the area leaves room for with three states, and no more than a list holds; the cut is S2.2's own program
given that number (s2_2_shares.shares).

**S4.4b, the four** (`four`): more than one located bit of a frame standing changed by writes. One run: the first
set of four cells the script of section 45 found — the first frame's, as host/s4_b5_states.py names the sets — each
cell turned over by a write of its own, in the order of the cells' numbers, each stream built from a reading that
already has the cells before it turned; the frames read with all four standing; then each turned back, in the
opposite order.

**A run** of either part has three states. "The readings" are S4.1's: the RAM at all 64 addresses, the shift
registers' outputs at all 32 and the count of writes, each held by the prober to what it must be (A_EXPECT), and
the counter twice.

  * *before*: the readings, the frames, the readings.
  * *standing*: the readings; for each cell in turn a write that turns its bit over and the readings, held to the
    RAM with the cells turned so far; the frames; the readings.
  * *after*: the readings; for each cell, in the opposite order, a write that turns its bit back and the readings;
    the frames; the readings.

**The block** is the tightest that lets a run do that: the addresses of the cells; for each word of a frame in which
a cell of the run lies, one place whose mask has the bits of the run's cells there and no other; the write list —
each cell's flip in the order of the turns, then each again in the opposite order.

**The list of reads**: of the pass, the run's share; of the four, the column of the RAM and the column of the shift
registers' places, as in S4.1 (and the column after a frame written, where the address after it lies in neither).

Nothing is computed from an address but which column of the census it lies in and which address the census has
next; no address, word or bit is written in this program."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_b5_states as b5  # noqa: E402
from s4_1_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES, UP  # noqa: E402,F401

PASS, FOUR = "pass", "four"
KINDS = (PASS, FOUR)
STATES = ("before", "standing", "after")
S2_2 = ROOT / "evidence" / "s2_2_17A6_2026-11-22"      # the stored runs of S2.2: what every frame of block type 0 held under s2a
FOUND = b5.FOUND                                       # what the script of section 45 wrote: the sets of four, as places


def set_name(kind: str, run: int) -> str:
    """s4_4a0, s4_4a1, … are the runs of the pass; s4_4b is the one run of the four."""
    if kind not in KINDS or isinstance(run, bool) or not isinstance(run, int) or run < 0 or (kind == FOUR and run != 0):
        raise ValueError(f"no run {run!r} of a part {kind!r}")
    return f"s4_4a{run}" if kind == PASS else "s4_4b"


def with_its_frame(census: dict, ram_map: dict, far: int, cell: dict) -> dict:
    """A cell with its place, the frame it lies in, and the address the census has after that frame — and, where
    that address lies in another column than the frame, that column."""
    lay = s2_2_shares.layout(census)
    after = s2_2_shares.register_after(lay, far, 0)
    if after is None or after == far or after not in lay["block0"]:
        raise ValueError(f"the census has no address of block type 0 after {far:#010x}")
    column = next(c for c in s2_2_shares.columns(lay) if far in c)
    beyond = None if after in column else next(c for c in s2_2_shares.columns(lay) if after in c)
    return dict(cell, memory=cell["cell"] // st9.DEPTH, ram_address=cell["cell"] % st9.DEPTH, address=far, next=after, column_after=beyond)


def cells_of(kind: str, census: dict, ram_map: dict, found: dict | None) -> list[dict]:
    """The cells a run of a part turns over, in the order in which it turns them."""
    frames = st.frames_of(ram_map)
    st.column_of(census, frames)                          # the frames with cells lie in one column, or the map is none for this
    if kind == PASS:
        if len(frames) < 2:
            raise ValueError("the stored map has cells in one frame only: the pass turns a cell over in the first and in the last")
        return [with_its_frame(census, ram_map, far, st.the_cell(UP, ram_map, far)) for far in (frames[0], frames[-1])]
    if kind == FOUR:
        if found is None:
            raise ValueError("the sets of four were not given")
        four = b5.fours(found, ram_map)[0]                # the first frame's first set, its cells in the order of their numbers
        there = {c["cell"]: c for c in st.places_in(ram_map, four["frame"])}
        return [with_its_frame(census, ram_map, four["frame"], there[n]) for n in four["cells"]]
    raise ValueError(f"S4.4 has no part of the kind {kind!r} here")


def flip_of(cell: dict) -> int:
    return cell["word"] << 8 | cell["bit"]


def turned(ram: list[int], cells: list[dict]) -> list[int]:
    out = list(ram)
    for cell in cells:
        out = st.turned(out, cell)
    return out


def states(cells: list[dict]) -> list[dict]:
    """The three states of a run, each with what the RAM holds when its frames are read and how many writes are made
    in it."""
    if not cells:
        raise ValueError("a run with no cell")
    ram = st9.base()
    return [{"name": STATES[0], "ram": ram, "writes": 0},
            {"name": STATES[1], "ram": turned(ram, cells), "writes": len(cells)},
            {"name": STATES[2], "ram": ram, "writes": len(cells)}]


def accesses(design: dict, cells: list[dict]) -> list[tuple[int, int, int]]:
    """The list of accesses of a run: (kind, address, value) an entry, the marks with address 0. Every set of readings
    is held to what the RAM holds where it stands: as loaded, with the cells turned over whose first write stands
    before it and whose second does not."""
    reg = st9.registers(design)
    srl = st9.srl_words(design)
    out: list[tuple[int, int, int]] = []

    def readings(held: list[int]) -> None:
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_EXPECT, reg["RAM_DATA"], held[a]))
        for a in range(st9.SRL_DEPTH):
            out.append((A_WRITE, reg["SRL_ADDR"], a))
            out.append((A_EXPECT, reg["SRL_DATA"], srl[a]))
        out.append((A_EXPECT, reg["WRITES"], 0))          # no write to the RAM by user logic, and no shift, in any run of these parts
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    if not cells:
        raise ValueError("a run with no cell")
    n = len(cells)
    ram = st9.base()
    # before
    readings(ram)
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(ram)
    out.append((A_MARK, 0, MARK_END))
    # standing: each cell turned over in turn, and the frames read with all of them so
    readings(ram)
    for k in range(n):
        out.append(st.mark_write(k))
        readings(turned(ram, cells[:k + 1]))
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(turned(ram, cells))
    out.append((A_MARK, 0, MARK_END))
    # after: each turned back, the last first
    readings(turned(ram, cells))
    for k in range(n):
        out.append(st.mark_write(n + k))
        readings(turned(ram, cells[:n - 1 - k]))
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(ram)
    out.append((A_MARK, 0, MARK_END))
    return out


def write_list(cells: list[dict]) -> list[tuple[int, int]]:
    """Each cell's flip in the order of the turns, then each again in the opposite order."""
    return [(c["address"], flip_of(c)) for c in cells] + [(c["address"], flip_of(c)) for c in reversed(cells)]


def places(cells: list[dict]) -> list[tuple[int, int, int]]:
    """One place for each word of a frame in which a cell of the run lies: the bits of the run's cells there."""
    masks: dict[tuple[int, int], int] = {}
    for c in cells:
        masks[(c["address"], c["word"])] = masks.get((c["address"], c["word"]), 0) | 1 << c["bit"]
    return [(far, word, mask) for (far, word), mask in sorted(masks.items())]


def room(log: int, writes: int) -> int:
    """How many reads a state of a run of three states may have, by the result's area and by what a list holds."""
    fixed = 64 + st.FIXED_BLOCK + 2 * log + (2 + 2 * st.REGS + st.WRITE_RECORDS * writes) * st.REC
    return min(s2_2_shares.LIST_MAX, (st.RESULT_MAX_WORDS - fixed) // (len(STATES) * st.REC))


def shares(census: dict, log: int, writes: int, at_most: int | None = None) -> list[list[tuple[int, int]]]:
    """The reads of each run of the pass: S2.2's reads, cut into shares that leave room for the rest of a run.
    `at_most`: fewer reads a state than there is room for — the tests' made-up device is one share otherwise."""
    limit = room(log, writes)
    if at_most is not None:
        if isinstance(at_most, bool) or not isinstance(at_most, int) or at_most < 1:
            raise ValueError(f"{at_most!r} is no number of reads a state may have")
        limit = min(limit, at_most)
    if limit < 1:
        raise ValueError("the result's area leaves no room for a read")
    return s2_2_shares.shares(census, limit)


def reads_of_the_four(census: dict, ram_map: dict, srl_map: dict, cells: list[dict]) -> list[tuple[int, int]]:
    """The two columns S4.1's runs read, and the column after a frame written where the address after it lies in
    neither."""
    out = st.reads(UP, census, ram_map, srl_map)
    for c in cells:
        if c["column_after"] is not None and not any(far <= c["next"] < far + n for far, n in out):
            out = out + s2_2_shares.reads_of(c["column_after"])
    return out


def plan(kind: str, index: int, design: dict, census: dict, ram_map: dict, srl_map: dict, found: dict | None = None, at_most: int | None = None) -> dict:
    """Everything run `index` of a part is given and held to: its states, the list of accesses, the list of reads,
    the write block. `at_most`: see shares()."""
    cells = cells_of(kind, census, ram_map, found)
    entries = accesses(design, cells)
    log = st9.planned_log(entries, design)
    writes = st.n_writes(entries)
    wlist = write_list(cells)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    if kind == PASS:
        every = shares(census, len(log), writes, at_most)
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(every):
            raise ValueError(f"the pass has {len(every)} runs, 0 to {len(every) - 1}; {index!r} is none of them")
        rd, runs = every[index], len(every)
    else:
        if isinstance(index, bool) or index != 0:
            raise ValueError(f"the four is one run, 0; {index!r} is not it")
        rd, runs = reads_of_the_four(census, ram_map, srl_map, cells), 1
    block = st.write_block(sorted({c["address"] for c in cells}), places(cells), wlist)
    run_states = states(cells)
    words = st.result_words(len(run_states), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    n = len(cells)
    return {"kind": kind, "run": index, "runs": runs, "states": run_states, "reads": rd, "entries": entries, "log": log,
            "may_write": st9.may_write(entries, design), "acc": st9.acc_words(entries, design), "writes": writes,
            "cells": [dict(c, flip=flip_of(c), bit_before=st9.cell(st9.base(), c["cell"]) ^ int(c["inverted"]), writes=[k, 2 * n - 1 - k])
                      for k, c in enumerate(cells)],
            "write_list": wlist, "wblk": block, "hdr": 64 + st.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * st.REGS + len(run_states) * len(rd) + st.WRITE_RECORDS * writes, "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(st.DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    ram_map, srl_map, found = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text()), json.loads(FOUND.read_text())
    first = plan(PASS, 0, design, census, ram_map, srl_map, found)
    for kind, runs in ((PASS, first["runs"]), (FOUR, 1)):
        for k in range(runs):
            p = plan(kind, k, design, census, ram_map, srl_map, found)
            cells = ", ".join(f"cell {c['cell']} at {c['address']:#010x}/{c['word']}/{c['bit']} ({c['next']:#010x} after it"
                              + (", in the column after" if c["column_after"] else "") + ")" for c in p["cells"])
            print(f"{set_name(kind, k)}: {cells}; {p['writes']} writes; {len(p['entries'])} entries ({len(p['log'])} accesses), "
                  f"{len(p['reads'])} reads a state ({sum(n for _, n in p['reads'])} frames, {p['reads'][0][0]:#010x} .. "
                  f"{p['reads'][-1][0] + p['reads'][-1][1] - 1:#010x}), {p['records']} records, result {p['result_words']} words "
                  f"({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
