#!/usr/bin/env python3
"""S4.4e, round 1: what a run of stage 10 is given — docs/s4_plan.md, sections 63 and 64.

    s4_4e_states.py                prints the runs of both parts: the frame, the word, the places, those left out, and how large each result is

The design is s2a, as in S4.1 to S4.4d. S2.4 found every output of the four shift registers at a place that reads it
as it is, and nearly every one at a second place that reads it inverted. S4.4c and S4.4d wrote four of those places.
S4.4e asks every place from the write side; **round 1 is what the image as it is can go through**.

**The runs of a part**, by a rule fixed before anything was built (section 63), worked out here from the stored map
(srl_map.json) and the census and from nothing else — no address, word or bit is written in this program:

  * the frames in which the map has places that read as they are, in the order of their addresses;
  * in a frame, the words in which it has such places, the lower first;
  * in a word, the places in the order of their cells' numbers (cell = 32 x register + output);
  * **a place is left out if its cell has another place in the frame written or in the frame at the address the
    census has after it**: at a write the prober reads those two frames (reading C) and ends the run where any bit of
    either is not what was sent, and a second place of the output written may follow it.

A run is one word of one frame: every place of the rule there is turned over by a write and turned back by a second,
one after the other — S4.3's shape.

**The parts** (`zero`, `one`): every run begins by shifting 32 zeros, or 32 ones, into all four registers through the
design. The frames then hold what S2.4 stored for the registers all zero, or all one, and of both contents bit 5 of
the status is stored as quiet. Over an output that holds the part's value a place that reads as it is holds that
value.

**A run** has three states. "The readings" are the RAM at all 64 addresses, held to what the design loads; the shift
registers' outputs at all 32 addresses; the count, held: 32 shifts and no write of the RAM; and the counter twice.

  * *the base*: the 32 shifts; the readings, **the registers' outputs held to the part's value** (A_EXPECT: where
    they do not read so the run ends there, before anything is written); the frames; the readings.
  * *the places*: the readings, held; then for each place of the run but the last — a write that turns it over, the
    readings with **the registers' outputs recorded and not held** (A_READ), a write that turns the same place over
    again, the readings, recorded; then the last place — the write, the readings, **the frames, read while that
    place is turned over**, the readings.
  * *after*: the readings; the write that turns the last place back; the readings; the frames; the readings.

**The block** is the tightest that lets the run do that: one address that may be written; one place — that address,
the run's word, and a mask of the bits the run writes; the write list — each place's flip twice, in the rule's order.

**The list of reads**: the column of the RAM and the column of the shift registers' places, as in S4.1. Where the
address the census has after the frame written lies in neither — the frame is the last of its column — the column
in which that address lies is read as well, as S4.3 did.

Nothing is computed from an address but which column of the census it lies in and which address the census has next."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s2_4_states as st24  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4c_states as stc  # noqa: E402
from s4_1_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES, UP  # noqa: E402,F401

ZERO, ONE = "zero", "one"
PARTS = (ZERO, ONE)                                    # part 1 and part 2
VALUE = {ZERO: 0, ONE: 1}                              # what every output of the registers holds in the base of a part
LETTER = {ZERO: "z", ONE: "o"}                         # in the name of a set: s4_4ez0 is run 0 of part 1
BASE, PLACES, AFTER = "the base", "the places", "after"
STATES = (BASE, PLACES, AFTER)
STORED = stc.ALL_ZERO                                  # the stored runs of S2.4, part 1: every frame of block type 0 with the registers all zero, all one, all zero


def set_name(part: str, run: int) -> str:
    if part not in PARTS or isinstance(run, bool) or not isinstance(run, int) or run < 0:
        raise ValueError(f"no run {run!r} of a part {part!r}")
    return f"s4_4e{LETTER[part]}{run}"


def the_outputs(part: str) -> list[int]:
    """What the registers' outputs read at each of the 32 addresses in the base of a part."""
    if part not in PARTS:
        raise ValueError(f"S4.4e has no part {part!r}")
    return st24.uniform(VALUE[part])


def runs(census: dict, srl_map: dict) -> list[dict]:
    """The runs of a part, by the rule: for each, the address written, the word of the frame, the places written —
    each with its cell, its flip and the other places of its cell — the mask of their bits, the places the rule
    leaves out, the address the census has after the one written, and, where that address is in another column than
    the registers' places, that column."""
    by_cell = stc.places_of(srl_map)                      # a map that is none, or has a place twice, is refused
    plain = sorted({p["address"] for places in by_cell.values() for p in places if not p["inverted"]})
    if not plain:
        raise ValueError("the stored map has no place that reads an output as it is")
    column = st.column_of(census, st.frames_of(srl_map))
    lay = s2_2_shares.layout(census)
    cols = s2_2_shares.columns(lay)
    out: list[dict] = []
    for far in plain:
        after = s2_2_shares.register_after(lay, far, 0)
        if after is None or after == far or after not in lay["block0"]:
            raise ValueError(f"the census has no address of block type 0 after {far:#010x}")
        beyond = None if after in column else next(c for c in cols if after in c)
        there = sorted((p for places in by_cell.values() for p in places if p["address"] == far and not p["inverted"]),
                       key=lambda p: (p["cell"], p["word"], p["bit"]))
        for word in sorted({p["word"] for p in there}):
            taken, left = [], []
            for p in there:
                if p["word"] != word:
                    continue
                others = [q for q in by_cell[p["cell"]] if q is not p]
                p = dict(p, flip=p["word"] << 8 | p["bit"], others=others)
                (left if any(q["address"] in (far, after) for q in others) else taken).append(p)
            if not taken:
                raise ValueError(f"the rule leaves out every place of word {word} of {far:#010x}: a run with no place")
            out.append({"run": len(out), "address": far, "word": word, "places": taken, "left_out": left,
                        "mask": sum(1 << p["bit"] for p in taken), "next": after, "column_after": beyond})
    return out


def states(part: str, places: list[dict]) -> list[dict]:
    """The three states of a run: how many shifts the design has made when a state's frames are read, how many writes
    are made in the state, and which place stands turned over when its frames are read."""
    if part not in PARTS:
        raise ValueError(f"S4.4e has no part {part!r}")
    if not places:
        raise ValueError("a run with no place")
    d = st24.DEPTH
    return [{"name": BASE, "shifts": d, "writes": 0, "turned": None},
            {"name": PLACES, "shifts": d, "writes": 2 * len(places) - 1, "turned": len(places) - 1},
            {"name": AFTER, "shifts": d, "writes": 1, "turned": None}]


def accesses(part: str, design: dict, n_places: int) -> list[tuple[int, int, int]]:
    """The list of accesses of a run of `n_places` places: (kind, address, value) an entry, the marks with address 0.
    Before the first write the registers' outputs are held to the part's value; after it every reading of them is
    recorded and held to nothing. The RAM is held to what the design loads throughout, and the count to the 32
    shifts of the base."""
    if isinstance(n_places, bool) or not isinstance(n_places, int) or n_places < 1:
        raise ValueError("a run with no place")
    reg = st9.registers(design)
    ram, base = st9.base(), the_outputs(part)
    out: list[tuple[int, int, int]] = []
    shifts = 0

    def readings(held: bool) -> None:
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_EXPECT, reg["RAM_DATA"], ram[a]))
        for a in range(st9.SRL_DEPTH):
            out.append((A_WRITE, reg["SRL_ADDR"], a))
            out.append((A_EXPECT, reg["SRL_DATA"], base[a]) if held else (A_READ, reg["SRL_DATA"], 0))
        out.append((A_EXPECT, reg["WRITES"], shifts << 16))   # the high half: shifts; the low half: writes to the RAM by user logic, none
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    for word in st24.shifts(base):                         # the base: the part's value into all four, 32 times
        out.append((A_WRITE, reg["SRL_DATA"], word))
        shifts += 1
    readings(True)
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(True)
    out.append((A_MARK, 0, MARK_END))
    # the places: all but the last turned over and back; the last turned over, and the frames read with it so
    last = n_places - 1
    readings(True)
    for k in range(last):
        out.append(st.mark_write(2 * k))
        readings(False)
        out.append(st.mark_write(2 * k + 1))
        readings(False)
    out.append(st.mark_write(2 * last))
    readings(False)
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(False)
    out.append((A_MARK, 0, MARK_END))
    # after: the last place turned back
    readings(False)
    out.append(st.mark_write(2 * last + 1))
    readings(False)
    out.append((A_MARK, 0, MARK_FRAMES))
    readings(False)
    out.append((A_MARK, 0, MARK_END))
    return out


def reads(census: dict, ram_map: dict, srl_map: dict, run: dict) -> list[tuple[int, int]]:
    """The list of reads of a run: the two columns S4.1's runs read, and the column after the frame written where the
    address after it lies in neither."""
    out = st.reads(UP, census, ram_map, srl_map)
    if run["column_after"] is not None and not any(far <= run["next"] < far + n for far, n in out):
        out = out + s2_2_shares.reads_of(run["column_after"])
    return out


def plan(part: str, index: int, design: dict, census: dict, ram_map: dict, srl_map: dict) -> dict:
    """Everything run `index` of a part is given and held to: its places, its states, the list of accesses, the list
    of reads, the write block. (A part that is none is refused where its list of accesses is made.)"""
    every = runs(census, srl_map)
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(every):
        raise ValueError(f"a part has {len(every)} runs, 0 to {len(every) - 1}; {index!r} is none of them")
    run = every[index]
    far = run["address"]
    value = VALUE[part] if part in PARTS else None
    entries = accesses(part, design, len(run["places"]))
    rd = reads(census, ram_map, srl_map, run)
    log = st9.planned_log(entries, design)
    writes = st.n_writes(entries)
    wlist = [(far, p["flip"]) for p in run["places"] for _ in range(2)]
    block = st.write_block([far], [(far, run["word"], run["mask"])], wlist)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    run_states = states(part, run["places"])
    words = st.result_words(len(run_states), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"part": part, "value": value, "run": index, "runs": len(every), "states": run_states, "reads": rd, "entries": entries, "log": log,
            "may_write": st9.may_write(entries, design), "acc": st9.acc_words(entries, design), "writes": writes,
            "write": {"address": far, "next": run["next"], "word": run["word"], "mask": run["mask"], "column_after": run["column_after"]},
            "places": [dict(p, bit_before=value ^ int(p["inverted"])) for p in run["places"]], "left_out": run["left_out"],
            "write_list": wlist, "wblk": block, "hdr": 64 + st.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * st.REGS + len(run_states) * len(rd) + st.WRITE_RECORDS * writes, "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(st.DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    ram_map, srl_map = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())
    for part in PARTS:
        for run in runs(census, srl_map):
            p = plan(part, run["run"], design, census, ram_map, srl_map)
            cells = [q["cell"] for q in p["places"]]
            left = [q["cell"] for q in p["left_out"]]
            print(f"{set_name(part, run['run'])}: the registers all {part}; {p['write']['address']:#010x} word {p['write']['word']}, {len(cells)} places "
                  f"(cells {cells[0]} to {cells[-1]})" + (f", left out: cells {left}" if left else ", none left out") + f", {p['writes']} writes, "
                  f"{p['write']['next']:#010x} after it" + (" — in the column after" if p["write"]["column_after"] else "")
                  + f"; {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state ({sum(n for _, n in p['reads'])} frames), "
                  f"may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
