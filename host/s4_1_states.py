#!/usr/bin/env python3
"""S4.0, S4.1 and S4.2: what a run of stage 10 is given — docs/s4_plan.md, sections 14, 15, 24 and 25.

    s4_1_states.py                 prints the six runs: states, accesses, reads, writes, and how large each result is

The design is s2a (pl/s2a/design.json): a LUT RAM of 64 x 4 bits behind an address and a data register, four shift
registers whose outputs can be read, a counter, and the design's own count of the writes user logic made.

**The runs.** All of stage 10 (prober/sm.h): the list of reads and the list of accesses of stage 9, and for a run
that writes, the write block.

  * `none` (the set s4_0): no write. One state — the first state of S2.3's code run, made by the program that made
    it then (s2_3_states): the RAM written to all zero through the design and read back, the frames, the RAM again.
  * `loaded` (s4_1a): the first write, the RAM as the bitstream loaded it. Three states, before, the write, after.
    Nothing writes the RAM; the design's count of writes must read 0 throughout.
  * `set` (s4_1b): as `loaded`, but the first state begins by writing the RAM through the design to S2.3's code
    state 0, and every reading of the RAM is held to that; the count of writes to 64. **The frame this run writes
    holds none of the cells that state sets**: code state 0 sets the cells at the odd addresses of the RAM, and by
    S2.3's map the frame written has the even ones. It was meant to send back a frame that is not the frame loaded
    and did not; nothing here held the state to the frame, and it was found after the run (docs/s4_plan.md,
    section 20). The run is left as it was made.
  * `ones` (s4_1c): as `set`, with every cell of the RAM set to one. Every frame with cells of the RAM then differs
    from the frame loaded, the frame written among them.
  * `up` (s4_2a) and `down` (s4_2b), the runs of S4.2: **one bit of the frame written is changed by a write, and
    changed back by a second.** `up` is `loaded` and `down` is `ones`, each with a state more and with two writes:
    before; the flip — the write sends the frame with one bit turned over, and from then on the readings of the RAM
    are held to the state with that one cell changed; the flip back — the same bit turned over again, and the
    readings held to the state as it was; after. The bit is the place the stored map has for a cell (`the_cell`):
    in `up` the lowest-numbered cell of the frame written, which holds zero; in `down` the highest-numbered cell in
    the frame's other word, which holds one. The block names that one place, a mask of one bit, and nothing else
    may be flipped.

What the frame written holds of what the state set is in the plan of every run that writes (`write`: `cells`,
`cells_set`): by the stored map, the cells of the RAM in that frame, and how many of them the run's state sets.
`loaded` and `up` must set none, `ones` and `down` every one, and a plan in which that is not so is refused
(`SET_IN_THE_FRAME_WRITTEN`). `set` is held to neither — it was made before anything asked — and with the map
S2.3 stored the number is 0 of 64, which a test holds (tests/test_s4_host.py).

A state of the last two is: the readings — the RAM at all 64 addresses, the shift registers' outputs at all 32, the
count of writes, each held by the prober to what it must be (A_EXPECT), and the counter read twice — then the frames,
then the readings again. In the middle state the write stands between two sets of readings, before the frames.

**The write** is one in the runs of S4.1: the frame at the first of the addresses in which S2.3 found cells of the
RAM, sent back as read, the frame at the next address after it. No bit is changed, and the block names no place that
may be: a flip would be refused by the prober whatever a list said. The runs of S4.2 write the same frame twice.

**The list of reads**: the column of block type 0 in which the RAM's cells lie, read in threes as S2.3 read it; and
for the two runs that write, the column in which the shift registers' places lie, the same way. Which addresses
those are comes from the census and from what S2.3 and S2.4 stored (ram_map.json, srl_map.json), and from nowhere
else. Nothing is computed from an address but which column of the census it lies in, and which address the census
has next."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES  # noqa: E402,F401

DESIGN = ROOT / "pl" / "s2a" / "design.json"
RAM_MAP = ROOT / "evidence" / "s2_3_17A6_2026-11-23" / "ram_map.json"      # what S2.3 found: which bit is which cell of the RAM
SRL_MAP = ROOT / "evidence" / "s2_4b_17A6_2026-11-23" / "srl_map.json"     # what S2.4 found: the places of the shift registers' outputs
NONE, LOADED, SET, ONES, UP, DOWN = "none", "loaded", "set", "ones", "up", "down"
KINDS = (NONE, LOADED, SET, ONES, UP, DOWN)
FLIPS = (UP, DOWN)                                     # the runs of S4.2: a bit changed by a write, and changed back by a second
SETS_THE_RAM = (SET, ONES, DOWN)                       # the runs whose first state begins by writing the RAM through the design
# of the cells of the RAM in the frame a run writes, how many its state must set; `set` is held to no number (above)
NO_CELL, EVERY_CELL = "none", "all"
SET_IN_THE_FRAME_WRITTEN = {LOADED: NO_CELL, ONES: EVERY_CELL, UP: NO_CELL, DOWN: EVERY_CELL}
# ---- what the prober has (prober/sm.h, stage 10)
MARK_WRITE = 2                                         # a mark: this in the low byte of its value, the entry of the write list above it
FLIP_NONE = 0xFFFFFFFF
WBLK_MAGIC = 0x31574D53                                # "SMW1"
MAX_WRITE_FARS, MAX_PLACES, MAX_WRITES = 4, 8, 128
WB_FARS, WB_N_PLACES, WB_PLACES, WB_N_ENTRIES, WB_ENTRIES = 2, 6, 7, 31, 32
FRAME_WORDS = 101
REGS, WRITE_RECORDS = 5, 5                             # registers read before the first state and after the last; records of one write
REC, FIXED_BLOCK = st9.REC, st9.FIXED_BLOCK
RESULT_MAX_WORDS = st9.RESULT_MAX_WORDS


def frames_of(found: dict) -> list[int]:
    """The frame addresses in which a stored map has its places, in order. A map that is not one is refused."""
    entries = found.get("entries") if isinstance(found, dict) else None
    if not isinstance(entries, list) or not entries:
        raise ValueError("the stored map has no entries")
    out = set()
    for e in entries:
        a = e.get("address") if isinstance(e, dict) else None
        parts = a.split("/") if isinstance(a, str) else []
        if len(parts) != 3 or not parts[0].startswith("0x"):
            raise ValueError(f"an entry of the stored map has no address of the form frame/word/bit: {a!r}")
        out.add(int(parts[0], 16))
    return sorted(out)


def column_of(census: dict, frames: list[int]) -> list[int]:
    """The column of block type 0 of the census in which all the given frames lie."""
    cols = [c for c in s2_2_shares.columns(s2_2_shares.layout(census)) if set(c) & set(frames)]
    if len(cols) != 1 or not set(frames) <= set(cols[0]):
        raise ValueError("the frames do not lie in one column of block type 0 of the census")
    return cols[0]


def target(census: dict, ram_map: dict) -> tuple[int, int]:
    """The address a run of S4.1 writes, and the address the census has next: the first of the frames in which S2.3
    found cells of the RAM. The next address must be one of those frames too (docs/s4_plan.md, section 4, point 2)."""
    frames = frames_of(ram_map)
    column = column_of(census, frames)
    first = frames[0]
    at = column.index(first)
    if at + 1 >= len(column) or column[at + 1] not in frames:
        raise ValueError("the address after the first frame with cells is not a frame with cells")
    return first, column[at + 1]


def cells_in(ram_map: dict, far: int) -> list[int]:
    """The cells of the RAM a stored map has in the frame at an address — their numbers, as S2.3 numbered them."""
    frames_of(ram_map)                                 # a map that is not one is refused
    out = []
    for e in ram_map["entries"]:
        n = e.get("cell")
        if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < st9.MEMORIES * st9.DEPTH:
            raise ValueError(f"an entry of the stored map is of no cell of the RAM: {n!r}")
        if int(e["address"].split("/")[0], 16) == far:
            out.append(n)
    if len(set(out)) != len(out):
        raise ValueError(f"the stored map has a cell twice in the frame {far:#010x}")
    return sorted(out)


def written(kind: str, ram: list[int], ram_map: dict, far: int) -> tuple[int, int]:
    """Of the frame a run writes: how many cells of the RAM the map has in it, and how many of those the run's state
    sets. Held to what the run is for: a run that is to send back a frame as it was loaded sets none of them, a run
    that is to send back a frame that is not sets every one; the run `set` is held to neither."""
    there = cells_in(ram_map, far)
    are_set = [n for n in there if st9.cell(ram, n)]
    if not there:
        raise ValueError(f"the stored map has no cell of the RAM in the frame written, {far:#010x}")
    if SET_IN_THE_FRAME_WRITTEN.get(kind) == EVERY_CELL and len(are_set) != len(there):
        raise ValueError(f"the run `{kind}` is to write a frame whose cells are all set; its state sets {len(are_set)} of the {len(there)} in {far:#010x}")
    if SET_IN_THE_FRAME_WRITTEN.get(kind) == NO_CELL and are_set:
        raise ValueError(f"the run `{kind}` is to write a frame none of whose cells is set; its state sets {len(are_set)} of the {len(there)} in {far:#010x}")
    return len(there), len(are_set)


def places_in(ram_map: dict, far: int) -> list[dict]:
    """The cells of the RAM a stored map has in the frame at an address, each with its place: the cell's number, the
    word of the frame, the bit of the word, and whether the map has the place as inverted. In the order of the cells'
    numbers. An entry whose place is no place of a frame, or that does not say whether it is inverted, is refused."""
    cells_in(ram_map, far)                             # a map that is not one, a cell that is none, a cell twice: refused
    out = []
    for e in ram_map["entries"]:
        at, word, bit = e["address"].split("/")
        if int(at, 16) != far:
            continue
        if not word.isdigit() or not bit.isdigit() or int(word) >= FRAME_WORDS or int(bit) >= 32:
            raise ValueError(f"an entry of the stored map is at no place of a frame: {e['address']!r}")
        if not isinstance(e.get("inverted"), bool):
            raise ValueError(f"the stored map does not say whether the place {e['address']} is inverted")
        out.append({"cell": e["cell"], "word": int(word), "bit": int(bit), "inverted": e["inverted"]})
    if len({(c["word"], c["bit"]) for c in out}) != len(out):
        raise ValueError(f"the stored map has two cells at one place of the frame {far:#010x}")
    return sorted(out, key=lambda c: c["cell"])


def the_cell(kind: str, ram_map: dict, far: int) -> dict:
    """The cell a run of S4.2 flips, by the rule fixed before anything was built (docs/s4_plan.md, section 24): of the
    cells the stored map has in the frame written, `up` takes the one with the lowest number; `down` the one with the
    highest number among those in another word of the frame than that one. With the cell: its memory and its address
    in the RAM, as S2.3 numbered the cells (cell = 64 x memory + address)."""
    if kind not in FLIPS:
        raise ValueError(f"the run `{kind}` flips no bit")
    there = places_in(ram_map, far)
    if not there:
        raise ValueError(f"the stored map has no cell of the RAM in the frame written, {far:#010x}")
    lowest = there[0]
    if kind == DOWN:
        other = [c for c in there if c["word"] != lowest["word"]]
        if not other:
            raise ValueError(f"every cell of the frame {far:#010x} lies in one word: the rule names no cell for the run `{kind}`")
    cell = lowest if kind == UP else other[-1]
    return dict(cell, memory=cell["cell"] // st9.DEPTH, ram_address=cell["cell"] % st9.DEPTH)


def turned(ram: list[int], cell: dict) -> list[int]:
    """A state of the RAM with one cell turned over."""
    return [v ^ (1 << cell["memory"] if a == cell["ram_address"] else 0) for a, v in enumerate(ram)]


def reads(kind: str, census: dict, ram_map: dict, srl_map: dict) -> list[tuple[int, int]]:
    out = s2_2_shares.reads_of(column_of(census, frames_of(ram_map)))
    if kind != NONE:
        out = out + s2_2_shares.reads_of(column_of(census, frames_of(srl_map)))
    return out


def mark_write(entry: int) -> tuple[int, int, int]:
    if not 0 <= entry < MAX_WRITES:
        raise ValueError(f"the write list has no entry {entry}")
    return (A_MARK, 0, MARK_WRITE | entry << 8)


def states(kind: str, cell: dict | None = None) -> list[dict]:
    """The states of a run, each with what the RAM holds when its frames are read and whether a write is made in it.
    Of a run that flips a bit (`cell`: the cell whose place it is): a state with a write says which entry of the
    write list it is and what the RAM holds before it."""
    if kind == NONE:
        return st9.code_run()[:1]                      # S2.3's first state: the base, all zero, written through the design
    if kind not in (LOADED, SET, ONES, UP, DOWN):
        raise ValueError(f"no run of the kind {kind!r}")
    if kind in FLIPS:
        if cell is None:
            raise ValueError(f"the run `{kind}` flips a bit, and no cell was given")
        ram = st9.base() if kind == UP else [2 ** st9.MEMORIES - 1] * st9.DEPTH
        other = turned(ram, cell)
        return [{"name": "before", "kind": kind, "ram": ram, "write": False},
                {"name": "the flip", "kind": kind, "ram": other, "write": True, "entry": 0, "before": ram},
                {"name": "the flip back", "kind": kind, "ram": ram, "write": True, "entry": 1, "before": other},
                {"name": "after", "kind": kind, "ram": ram, "write": False}]
    ram = {LOADED: st9.base(), SET: st9.code(0), ONES: [2 ** st9.MEMORIES - 1] * st9.DEPTH}[kind]
    return [{"name": name, "kind": kind, "ram": ram, "write": name == "the write"} for name in ("before", "the write", "after")]


def accesses(kind: str, design: dict, cell: dict | None = None) -> list[tuple[int, int, int]]:
    """The list of accesses of a run: (kind, address, value) an entry, the marks with address 0. The readings before
    a write are held to what the RAM holds before it, those after it — and after the frames — to what the state
    holds: in a run that flips a bit the two differ in one cell, in every other run they are the same."""
    if kind == NONE:
        return st9.accesses(states(kind), design)      # as S2.3 made that state, entry for entry
    reg = st9.registers(design)
    srl = st9.srl_words(design)
    run = states(kind, cell)
    first = run[0]["ram"]
    writes = 0
    out: list[tuple[int, int, int]] = []

    def readings(ram: list[int]) -> None:
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_EXPECT, reg["RAM_DATA"], ram[a]))
        for a in range(st9.SRL_DEPTH):
            out.append((A_WRITE, reg["SRL_ADDR"], a))
            out.append((A_EXPECT, reg["SRL_DATA"], srl[a]))
        out.append((A_EXPECT, reg["WRITES"], writes))  # the low half: writes to the RAM by user logic; the high half: shifts, none
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    if kind in SETS_THE_RAM:                           # the RAM set through the design, every address, before anything is read
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_WRITE, reg["RAM_DATA"], first[a]))
            writes += 1
    for state in run:
        readings(state.get("before", state["ram"]))
        if state["write"]:
            out.append(mark_write(state.get("entry", 0)))
            readings(state["ram"])
        out.append((A_MARK, 0, MARK_FRAMES))
        readings(state["ram"])
        out.append((A_MARK, 0, MARK_END))
    return out


def write_block(fars: list[int], places: list[tuple[int, int, int]], entries: list[tuple[int, int]]) -> list[int]:
    """The write block as the prober takes it: the addresses a run may write, the places it may flip — (address, word
    of the frame, mask of the word's bits) — and the write list, an entry (address, flip). A run with no write has
    no block: an empty list."""
    if not entries:
        if fars or places:
            raise ValueError("a block with no write names addresses or places")
        return []
    if not 1 <= len(fars) <= MAX_WRITE_FARS or len(set(fars)) != len(fars):
        raise ValueError(f"a block names one to {MAX_WRITE_FARS} addresses, each once")
    if len(places) > MAX_PLACES or len(entries) > MAX_WRITES:
        raise ValueError(f"a block has at most {MAX_PLACES} places and {MAX_WRITES} writes")
    for far, word, mask in places:
        if far not in fars or not 0 <= word < FRAME_WORDS or not 0 <= mask < 2 ** 32:
            raise ValueError(f"({far:#x}, {word}, {mask:#x}) is no place of an address the block names")
    for far, flip in entries:
        if far not in fars:
            raise ValueError(f"a write at {far:#010x}, which the block does not name")
        if flip != FLIP_NONE and not any(p[0] == far and p[1] == flip >> 8 and (flip & 0xFF) < 32 and p[2] >> (flip & 0xFF) & 1 for p in places):
            raise ValueError(f"a flip {flip:#x} at {far:#010x} that no place of the block allows")
    words = [0] * (WB_ENTRIES + 2 * len(entries))
    words[0], words[1] = WBLK_MAGIC, len(fars)
    words[WB_FARS:WB_FARS + len(fars)] = fars
    words[WB_N_PLACES] = len(places)
    for i, p in enumerate(places):
        words[WB_PLACES + 3 * i:WB_PLACES + 3 * i + 3] = list(p)
    words[WB_N_ENTRIES] = len(entries)
    for i, e in enumerate(entries):
        words[WB_ENTRIES + 2 * i:WB_ENTRIES + 2 * i + 2] = list(e)
    return words


def n_writes(entries: list[tuple[int, int, int]]) -> int:
    return sum(1 for kind, addr, value in entries if kind == A_MARK and addr == 0 and value & 0xFF == MARK_WRITE)


def result_words(n_states: int, n_reads: int, n_log: int, writes: int) -> int:
    """How many words the result of a run that went through has: the header, the PL block with its log, the records —
    the reference frame twice, the five registers twice, the reads of every state, five records a write."""
    return 64 + FIXED_BLOCK + 2 * n_log + (2 + 2 * REGS + n_states * n_reads + WRITE_RECORDS * writes) * REC


def plan(kind: str, design: dict, census: dict, ram_map: dict, srl_map: dict) -> dict:
    """Everything a run is given and held to: its states, the list of accesses, the list of reads, the write block."""
    cell = the_cell(kind, ram_map, target(census, ram_map)[0]) if kind in FLIPS else None
    run = states(kind, cell)
    entries = accesses(kind, design, cell)
    rd = reads(kind, census, ram_map, srl_map)
    log = st9.planned_log(entries, design)
    writes = n_writes(entries)
    if kind == NONE:
        fars, places, wlist, at = [], [], [], None
    else:
        first, after = target(census, ram_map)
        cells, cells_set = written(kind, run[0]["ram"], ram_map, first)
        fars, places, wlist, at = [first], [], [(first, FLIP_NONE)], {"address": first, "next": after, "cells": cells, "cells_set": cells_set}
    if cell is not None:                               # S4.2: the one place, a mask of one bit; the same bit turned over twice
        flip = cell["word"] << 8 | cell["bit"]
        places, wlist = [(first, cell["word"], 1 << cell["bit"])], [(first, flip)] * 2
        at.update(cell=cell, flip=flip, bit_before=st9.cell(run[0]["ram"], cell["cell"]) ^ int(cell["inverted"]))
    block = write_block(fars, places, wlist)           # no place in S4.0 and S4.1: nothing may be flipped there
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    words = result_words(len(run), len(rd), len(log), writes)
    if words > RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {RESULT_MAX_WORDS}")
    return {"kind": kind, "states": run, "reads": rd, "entries": entries, "log": log, "may_write": st9.may_write(entries, design),
            "acc": st9.acc_words(entries, design), "writes": writes, "write": at, "write_list": wlist, "wblk": block,
            "hdr": 64 + FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * REGS + len(run) * len(rd) + WRITE_RECORDS * writes,
            "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    ram_map, srl_map = json.loads(RAM_MAP.read_text()), json.loads(SRL_MAP.read_text())
    for kind in KINDS:
        p = plan(kind, design, census, ram_map, srl_map)
        at = "no write" if p["write"] is None else (f"{'one write' if p['writes'] == 1 else str(p['writes']) + ' writes'} at {p['write']['address']:#010x} "
                                                    f"({p['write']['cells_set']} of its {p['write']['cells']} cells of the RAM set), {p['write']['next']:#010x} after it")
        if kind in FLIPS:
            c = p["write"]["cell"]
            at += (f", each with word {c['word']} bit {c['bit']} turned over — cell {c['cell']}, memory {c['memory']} at RAM address {c['ram_address']}; "
                   f"the bit reads {p['write']['bit_before']} before the first")
        print(f"{kind}: {len(p['states'])} states, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, "
              f"{at}, may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
