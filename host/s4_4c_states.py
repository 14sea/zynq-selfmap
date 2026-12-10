#!/usr/bin/env python3
"""S4.4c and S4.4d: what a run of stage 10 is given — docs/s4_plan.md, sections 49 and 50.

    s4_4c_states.py                prints the runs of both parts: the place, the writes, the shifts, the reads, and how large each result is

The design is s2a, as in S4.1 to S4.4b. These are the first runs that write a frame in which S2.4 found places of the
shift registers' outputs. S2.4 found them by reading only: every output at a place that reads it as it is, nearly
every one at a second place that reads it inverted; what a write to such a place does was left to S4.

**The four places**, one a run, by a rule fixed before anything was built (section 49) and taken from the stored map
(srl_map.json) and from nowhere else:

  1. *a place that reads as it is* (`as it is`): in the first frame, by address, that has such places, the place of
     the cell with the lowest number among the cells that have exactly two places;
  2. *its partner* (`the partner`): the other place of that cell, which reads it inverted;
  3. *a place that read otherwise before any shift* (`otherwise before any shift`): of the cell with the lowest number
     that has one — the map marks such a place;
  4. *the one place of an output that has only one* (`the only place`): of the cell with the lowest number that has
     exactly one place.

A cell of the map is an output of a register: cell = 32 x register + output, as S2.4 numbered them.

**The base.** Every run begins by shifting 32 zeros into all four registers, through the design. The four frames then
hold what S2.4 stored for the registers all zero, and of that content bit 5 of the status is stored as quiet (section
49, the rule proposed; section 50, point 4). A place that reads as it is then holds 0, one that reads inverted 1.

**S4.4c, a place written and written back** (`place`), three states:

  * *the base*: the 32 shifts; the readings — the RAM at all 64 addresses, held to what the design loads; **the shift
    registers' outputs at all 32 addresses, held to zero** (A_EXPECT: where they do not read so the run ends there,
    before anything is written); the count, held: 32 shifts and no write of the RAM; the counter twice — the frames,
    the readings.
  * *turned over*: a write that turns the place over; the readings, **the shift registers' outputs recorded and not
    held** (A_READ); the frames; the readings, recorded.
  * *turned back*: a write that turns the same place over again, whatever was read before it; the readings, recorded;
    the frames; the readings.

**S4.4d, a place written and the registers then shifted** (`shift`), four states: the base; turned over, as above; *one
shift* of zero, the readings recorded, the frames, the readings; *shifted through* — 32 shifts of zero more — the
same. One write and none back. The count is held in every state: 32, 32, 33 and 65 shifts.

**The block** names the one address, the one place with a mask of one bit, and the write list: the flip of that bit,
twice in a run of S4.4c and once in a run of S4.4d.

**The list of reads**: the column of the RAM and the column of the shift registers' places, as in S4.1.

Nothing is computed from an address but which column of the census it lies in and which address the census has next;
no address, word or bit is written in this program."""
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
from s4_1_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES, UP  # noqa: E402,F401

PLACE, SHIFT = "place", "shift"
KINDS = (PLACE, SHIFT)
LETTER = {PLACE: "c", SHIFT: "d"}
AS_IT_IS, PARTNER, OTHERWISE, ONLY = "as it is", "the partner", "otherwise before any shift", "the only place"
RULES = (AS_IT_IS, PARTNER, OTHERWISE, ONLY)           # run 1, 2, 3, 4 of either part
RUNS = len(RULES)
BASE, OVER, BACK, ONE, THROUGH = "the base", "turned over", "turned back", "one shift", "shifted through"
STATES = {PLACE: (BASE, OVER, BACK), SHIFT: (BASE, OVER, ONE, THROUGH)}
ALL_ZERO = ROOT / "evidence" / "s2_4_17A6_2026-11-23"   # the stored runs of S2.4, part 1: what every frame of block type 0 held with the registers all zero
MARKED = "before_any_shift"                            # what an entry of the stored map has where its place read otherwise before any shift


def set_name(kind: str, run: int) -> str:
    """s4_4c1 to s4_4c4 are the runs of S4.4c, s4_4d1 to s4_4d4 those of S4.4d: numbered as section 49 numbers them."""
    if kind not in KINDS or isinstance(run, bool) or not isinstance(run, int) or not 1 <= run <= RUNS:
        raise ValueError(f"no run {run!r} of a part {kind!r}")
    return f"s4_4{LETTER[kind]}{run}"


def places_of(srl_map: dict) -> dict[int, list[dict]]:
    """Every place the stored map has, by cell, a cell's places in the order of their addresses. A map that is not
    one, a place that is no bit of a frame, a place twice, a cell that is no output of a register, or an entry that
    does not say whether it is inverted: refused."""
    st.frames_of(srl_map)                                 # a map that is not one is refused
    out: dict[int, list[dict]] = {}
    seen = set()
    for e in srl_map["entries"]:
        far, word, bit = e["address"].split("/")
        n = e.get("cell")
        if isinstance(n, bool) or not isinstance(n, int) or not 0 <= n < st24.CELLS:
            raise ValueError(f"an entry of the stored map is of no output of a shift register: {n!r}")
        if not (word.isascii() and word.isdigit() and bit.isascii() and bit.isdigit()) or int(word) >= st.FRAME_WORDS or int(bit) >= 32:
            raise ValueError(f"an entry of the stored map is at no place of a frame: {e['address']!r}")
        if not isinstance(e.get("inverted"), bool):
            raise ValueError(f"the stored map does not say whether the place {e['address']} is inverted")
        at = (int(far, 16), int(word), int(bit))
        if at in seen:
            raise ValueError(f"the stored map has the place {e['address']} twice")
        seen.add(at)
        out.setdefault(n, []).append({"cell": n, "register": n // st24.DEPTH, "output": n % st24.DEPTH, "address": at[0], "word": at[1], "bit": at[2],
                                      "inverted": e["inverted"], "otherwise_before_any_shift": MARKED in e})
    return {n: sorted(places, key=lambda p: (p["address"], p["word"], p["bit"])) for n, places in sorted(out.items())}


def the_places(srl_map: dict) -> list[dict]:
    """The four places, in the order of the runs, each with the rule that names it and the other places of its cell."""
    by_cell = places_of(srl_map)
    plain = [p for places in by_cell.values() for p in places if not p["inverted"]]
    if not plain:
        raise ValueError("the stored map has no place that reads an output as it is")
    first = min(p["address"] for p in plain)
    two = [n for n, places in by_cell.items() if len(places) == 2 and any(p["address"] == first and not p["inverted"] for p in places)]
    if not two:
        raise ValueError(f"no cell with exactly two places has one that reads as it is in {first:#010x}, the first frame with such places")
    as_it_is = next(p for p in by_cell[two[0]] if p["address"] == first and not p["inverted"])
    partner = next(p for p in by_cell[two[0]] if p is not as_it_is)
    if not partner["inverted"]:
        raise ValueError(f"both places of cell {two[0]} read it as it is: it has no partner that reads it inverted")
    marked = [p for places in by_cell.values() for p in places if p["otherwise_before_any_shift"]]
    if not marked:
        raise ValueError("the stored map marks no place as one that read otherwise before any shift")
    one = [n for n, places in by_cell.items() if len(places) == 1]
    if not one:
        raise ValueError("the stored map has no cell with exactly one place")
    chosen = [as_it_is, partner, marked[0], by_cell[one[0]][0]]     # `marked` and `one` are in the order of the cells' numbers
    if len({(p["address"], p["word"], p["bit"]) for p in chosen}) != RUNS:
        raise ValueError("the rule names one place for two runs")
    return [dict(p, rule=rule, others=[q for q in by_cell[p["cell"]] if q is not p]) for rule, p in zip(RULES, chosen)]


def with_its_frame(census: dict, srl_map: dict, place: dict) -> dict:
    """A place with the address the census has after its frame. That address must be a frame of the registers too:
    the second frame of the write's stream is then one whose content with the registers all zero is stored as quiet.
    (An address of another block type is no frame of the map, and is refused as that.)"""
    lay = s2_2_shares.layout(census)
    far = place["address"]
    after = s2_2_shares.register_after(lay, far, 0)
    if after is None or after == far:
        raise ValueError(f"the census has no address after {far:#010x}")
    if after not in st.frames_of(srl_map):
        raise ValueError(f"the address after {far:#010x} is {after:#010x}, in which the stored map has no place of the shift registers")
    return dict(place, next=after, flip=place["word"] << 8 | place["bit"], bit_before=int(place["inverted"]))


def states(kind: str) -> list[dict]:
    """The states of a run: how many shifts the design has made when a state's frames are read, and how many writes
    of a place are made in the state."""
    if kind not in KINDS:
        raise ValueError(f"S4.4 has no part of the kind {kind!r} here")
    d = st24.DEPTH
    made = {BASE: (d, 0), OVER: (d, 1), BACK: (d, 1), ONE: (d + 1, 0), THROUGH: (2 * d + 1, 0)}
    return [{"name": name, "shifts": made[name][0], "writes": made[name][1]} for name in STATES[kind]]


def accesses(kind: str, design: dict) -> list[tuple[int, int, int]]:
    """The list of accesses of a run: (kind, address, value) an entry, the marks with address 0. In the base the
    shift registers' outputs are held to zero; after the write every reading of them is recorded and held to nothing.
    The RAM is held to what the design loads throughout, and the count to the shifts made so far."""
    if kind not in KINDS:
        raise ValueError(f"S4.4 has no part of the kind {kind!r} here")
    reg = st9.registers(design)
    ram, zero = st9.base(), st24.uniform(0)
    out: list[tuple[int, int, int]] = []
    shifts = 0

    def shift(n: int) -> None:
        nonlocal shifts
        for _ in range(n):
            out.append((A_WRITE, reg["SRL_DATA"], 0))     # a write to the data register is one shift of zero into all four
        shifts += n

    def readings(held: bool) -> None:
        for a in range(st9.DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_EXPECT, reg["RAM_DATA"], ram[a]))
        for a in range(st9.SRL_DEPTH):
            out.append((A_WRITE, reg["SRL_ADDR"], a))
            out.append((A_EXPECT, reg["SRL_DATA"], zero[a]) if held else (A_READ, reg["SRL_DATA"], 0))
        out.append((A_EXPECT, reg["WRITES"], shifts << 16))   # the high half: shifts; the low half: writes to the RAM by user logic, none
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    def state(held: bool) -> None:
        readings(held)
        out.append((A_MARK, 0, MARK_FRAMES))
        readings(held)
        out.append((A_MARK, 0, MARK_END))

    shift(st24.DEPTH)                                      # the base: 32 zeros into all four
    state(True)
    out.append(st.mark_write(0))                           # turned over
    state(False)
    if kind == PLACE:
        out.append(st.mark_write(1))                       # turned back, whatever the design read
        state(False)
    else:
        shift(1)                                           # one shift
        state(False)
        shift(st24.DEPTH)                                  # shifted through
        state(False)
    return out


def write_list(kind: str, place: dict) -> list[tuple[int, int]]:
    """The flip of the one place: twice in a run that writes it back, once in a run that shifts instead."""
    return [(place["address"], place["flip"])] * (2 if kind == PLACE else 1)


def plan(kind: str, index: int, design: dict, census: dict, ram_map: dict, srl_map: dict) -> dict:
    """Everything run `index` (1 to 4) of a part is given and held to: its place, its states, the list of accesses,
    the list of reads, the write block. (A part that is none is refused where its list of accesses is made.)"""
    if isinstance(index, bool) or not isinstance(index, int) or not 1 <= index <= RUNS:
        raise ValueError(f"a part has {RUNS} runs, 1 to {RUNS}; {index!r} is none of them")
    place = with_its_frame(census, srl_map, the_places(srl_map)[index - 1])
    entries = accesses(kind, design)
    log = st9.planned_log(entries, design)
    writes = st.n_writes(entries)
    wlist = write_list(kind, place)
    rd = st.reads(UP, census, ram_map, srl_map)            # the column of the RAM and the column of the shift registers' places: the frame written and the one after it are of the second
    block = st.write_block([place["address"]], [(place["address"], place["word"], 1 << place["bit"])], wlist)
    run_states = states(kind)
    words = st.result_words(len(run_states), len(rd), len(log), writes)   # held to the result's area by a test, for the stored map (tests/test_s4_4c_host.py)
    return {"kind": kind, "run": index, "runs": RUNS, "states": run_states, "reads": rd, "entries": entries, "log": log,
            "may_write": st9.may_write(entries, design), "acc": st9.acc_words(entries, design), "writes": writes, "place": place,
            "write_list": wlist, "wblk": block, "hdr": 64 + st.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * st.REGS + len(run_states) * len(rd) + st.WRITE_RECORDS * writes, "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(st.DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    ram_map, srl_map = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())
    for kind in KINDS:
        for k in range(1, RUNS + 1):
            p = plan(kind, k, design, census, ram_map, srl_map)
            at = p["place"]
            others = ", ".join(f"{q['address']:#010x}/{q['word']}/{q['bit']}" + (" inverted" if q["inverted"] else "") for q in at["others"]) or "none"
            print(f"{set_name(kind, k)}: {at['rule']} — cell {at['cell']} (register {at['register']}, output {at['output']}) at "
                  f"{at['address']:#010x}/{at['word']}/{at['bit']}" + (", inverted" if at["inverted"] else "") + f", {at['next']:#010x} after it; "
                  f"the cell's other places: {others}; {p['writes']} write(s), states {[s['name'] for s in p['states']]}; "
                  f"{len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state ({sum(n for _, n in p['reads'])} frames), "
                  f"may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
