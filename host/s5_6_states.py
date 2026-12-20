#!/usr/bin/env python3
"""S5.6: what a run is given — docs/s5_plan.md, sections 21 and 22.

    s5_6_states.py                 prints the thirty runs: the lists, the frames, and how large each result is

The design is the family s5b (pl/s5b/design.json): 64 ordinary LUTs at sixteen sites of s5a, whose six inputs hang on
one another and on the six bits of the address register. **What hangs on what is not given to this program, and it
does not read the file that has it.** It is given the design's registers and sites, the contents of the members,
S5.2's table (evidence/s5_2_17A6/table.json) and the census.

**The members** p0 to p5: in p<j> every LUT holds binary digit j of the address, so that it gives what stands at its
input j.

**The base.** With the address register at zero every input that hangs on the register is zero, so every LUT gives
zero, so every input that hangs on a LUT is zero: all 64 outputs are zero in every member, whatever the nets are. With
all six bits at one, all are one. "The base readings" are those two, each held by the prober: the register written
and read back, both words of 32 outputs.

**Part 1, a run a member** (s5_6_p0 to s5_6_p5): stage 10 with no write, and one state. Before the frames: the die's
number; the base readings; `ONE` at each of the 64 numbers, at the base of all ones and at the base of zero, held;
each bit of the register turned alone from zero, and alone from all ones, both words recorded; the counter twice.
The frames: the columns in which the table has the cells of the 64 LUTs, whole, and the column of the address after
each frame that part 2 writes. After them: the base readings, the die's number, the counter.

**Part 2, 24 runs** (s5_6r0 to s5_6r23): run r is of member p<r div 4> and of the LUTs 16 x (r mod 4) to
16 x (r mod 4) + 15, which are two pairs of neighbouring sites. Stage 10, two states.

  * *before*: the die's number, the base readings, the counter; the frames; the base readings.
  * *the turns*: for each of the sixteen LUTs, with the register at zero: a write that turns the cell at address 0
    over; `ONE` held to one; both words of outputs recorded, and the counter; a write that turns it back; `ONE` held
    to zero, and both words held to zero. Then the base readings and the counter; the frames; the base readings and
    the die's number.

  Never two cells stand turned over, and the frames of both states are read with none. What a turn moves in the frames
  the three readings of each write show. The only writes of the list of accesses are of the three registers that select
  what is read.

  **The block**: the two addresses in which the table has the sixteen cells, for each the words they lie in with a mask
  of just those bits, and the write list: 32 entries.

  **The list of reads**: the columns of the two frames written, whole, and the column of the address after each where
  that is another one; and every read that delivers a frame with a cell of any of the 64 LUTs.

No frame address, word or bit is written in this program: all come from the table and the census. Nothing here reads a
result."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES  # noqa: E402
from s5_5_states import flip_of  # noqa: E402

DESIGN = ROOT / "pl" / "s5b" / "design.json"
TABLE = ROOT / "evidence" / "s5_2_17A6" / "table.json"                # what S5.2 found: which bit is which cell of which LUT of s5a
LUTS, DEPTH, WORD_LUTS, INPUTS, LUTS_A_SITE = 64, 64, 32, 6, 4
WORDS = LUTS // WORD_LUTS                                             # two words of outputs
MEMBERS = tuple(f"p{j}" for j in range(INPUTS))
ZERO, ALL = 0, DEPTH - 1                                              # the address register at the two bases
EVERY = (1 << WORD_LUTS) - 1
SAYS_ONE = 1 << 31                                                    # in what ONE reads: the output of the LUT of its number
IN = 1 << 31                                                          # in DNA_HIGH: the number is in
AS_LOADED, TURNS = "as loaded", "the turns"                           # the two parts' kinds of run
LUTS_A_RUN = 16
RUNS_A_MEMBER = LUTS // LUTS_A_RUN
RUNS = len(MEMBERS) * RUNS_A_MEMBER                                   # of part 2: 24
STATES = ("before", TURNS)


def member_of(name: str) -> int:
    if name not in MEMBERS:
        raise ValueError(f"the family has no member {name!r}")
    return MEMBERS.index(name)


def contents(member: str) -> tuple[int, ...]:
    """The words of the 64 LUTs in a member, bit a the content of address a: digit j of the address, in every LUT."""
    j = member_of(member)
    return (sum((a >> j & 1) << a for a in range(DEPTH)),) * LUTS


def set_of(member: str) -> str:
    """The name of a member's set of part 1 in the run script."""
    member_of(member)
    return f"s5_6_{member}"


def set_name(run: int) -> str:
    """The name of a set of part 2."""
    if isinstance(run, bool) or not isinstance(run, int) or not 0 <= run < RUNS:
        raise ValueError(f"part 2 of S5.6 has no run {run!r}")
    return f"s5_6r{run}"


def of_run(run: int) -> tuple[str, list[int]]:
    """The member of a run of part 2, and its LUTs."""
    set_name(run)
    first = LUTS_A_RUN * (run % RUNS_A_MEMBER)
    return MEMBERS[run // RUNS_A_MEMBER], list(range(first, first + LUTS_A_RUN))


def entries_of(design: dict, table: dict) -> list[dict]:
    """The 4,096 cells of the design with their places, in the order of the cells' numbers (64 x LUT + address): LUT k of
    site i of this design is LUT k of the site of s5a the design's record names, and the table has that one. A table
    that does not have such a LUT at that site and position, with every cell once at a place of its own, is refused."""
    luts, sites = table.get("luts") or [], design["lut"]["sites"]
    if len(sites) * LUTS_A_SITE != LUTS or [s["site"] for s in sites] != list(range(len(sites))):
        raise ValueError(f"the design's record is not of {LUTS // LUTS_A_SITE} sites of {LUTS_A_SITE} LUTs, in order")
    out, seen = [], set()
    for s in sites:
        for k in range(LUTS_A_SITE):
            n, lut = LUTS_A_SITE * s["s5a_site"] + k, LUTS_A_SITE * s["site"] + k
            t = luts[n] if 0 <= n < len(luts) else {}
            if (t.get("lut"), t.get("site"), t.get("position")) != (n, s["name"], s["positions"][k]) or len(t.get("places", [])) != DEPTH:
                raise ValueError(f"the table has no LUT {n} at {s['name']}, {s['positions'][k]}, with {DEPTH} places")
            for a, (far, word, bit) in enumerate(t["places"]):
                place = (int(far, 16), word, bit)
                if not 0 <= word < st.FRAME_WORDS or not 0 <= bit < 32 or place in seen:
                    raise ValueError(f"cell {a} of LUT {lut} is at {far}/{word}/{bit}: no place of a frame, or one the table has twice")
                seen.add(place)
                out.append({"cell": DEPTH * lut + a, "lut": lut, "lut_address": a, "site": s["site"], "name": s["name"], "position": s["positions"][k],
                            "address": place[0], "word": word, "bit": bit, "inverted": a in t["inverted"]})
    return out


def cells_of(entries: list[dict], luts: list[int], words) -> list[dict]:
    """The cells a run of part 2 turns: the one at address 0 of each of its LUTs, with what the member loads it with and
    what its bit then reads."""
    out = []
    for lut in luts:
        e = entries[DEPTH * lut]
        value = words[lut] & 1
        out.append(dict(e, loaded=value, bit_before=value ^ int(e["inverted"]), flip=flip_of(e)))
    return out


def schedule(cells: list[dict]) -> list[tuple[int, bool]]:
    """The writes of a run in order: (which cell of the run, whether it turns the cell back). A cell over, and back,
    before the next."""
    return [(n, back) for n in range(len(cells)) for back in (False, True)]


def base(reg: dict, out: list) -> None:
    """The base readings: all ones first, so that the register is left at zero."""
    for address, due in ((ALL, EVERY), (ZERO, 0)):
        out.append((A_WRITE, reg["LUT_ADDR"], address))
        out.append((A_EXPECT, reg["LUT_ADDR"], address))
        for w in range(WORDS):
            out.append((A_WRITE, reg["WORD"], w))
            out.append((A_EXPECT, reg["WORD"], w))
            out.append((A_EXPECT, reg["LUT_DATA"], due))


def number(reg: dict, out: list) -> None:
    """The die's number, as the design has it: recorded."""
    out.append((A_READ, reg["DNA_LOW"], 0))
    out.append((A_READ, reg["DNA_HIGH"], 0))


def counter(reg: dict, out: list) -> None:
    out.append((A_READ, reg["COUNT"], 0))
    out.append((A_READ, reg["COUNT"], 0))


def both_words(reg: dict, out: list, held: int | None = None) -> None:
    """Both words of outputs: recorded, or held to `held`."""
    for w in range(WORDS):
        out.append((A_WRITE, reg["WORD"], w))
        out.append((A_READ, reg["LUT_DATA"], 0) if held is None else (A_EXPECT, reg["LUT_DATA"], held))


def turned_alone() -> list[tuple[int, int, int]]:
    """The addresses at which part 1 turns a bit of the register alone: (the bit, the base it is turned from, the
    address) — from zero, then from all ones."""
    return [(i, start, start ^ 1 << i) for start in (ZERO, ALL) for i in range(INPUTS)]


def accesses_as_loaded(design: dict) -> list[tuple[int, int, int]]:
    """The list of accesses of a run of part 1: (kind, address, value) an entry, the marks with address 0."""
    reg = st9.registers(design)
    out: list[tuple[int, int, int]] = []
    number(reg, out)
    base(reg, out)
    for address, says in ((ALL, SAYS_ONE), (ZERO, 0)):                 # ONE at every number, at each base
        out.append((A_WRITE, reg["LUT_ADDR"], address))
        for x in range(LUTS):
            out.append((A_WRITE, reg["ONE"], x))
            out.append((A_EXPECT, reg["ONE"], says | x))
    for _, _, address in turned_alone():
        out.append((A_WRITE, reg["LUT_ADDR"], address))
        both_words(reg, out)
    out.append((A_WRITE, reg["LUT_ADDR"], ZERO))
    counter(reg, out)
    out.append((A_MARK, 0, MARK_FRAMES))
    base(reg, out)
    number(reg, out)
    counter(reg, out)
    out.append((A_MARK, 0, MARK_END))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out


def accesses_turns(design: dict, cells: list[dict]) -> list[tuple[int, int, int]]:
    """The list of accesses of a run of part 2."""
    reg, todo = st9.registers(design), schedule(cells)
    out: list[tuple[int, int, int]] = []
    number(reg, out)
    base(reg, out)
    counter(reg, out)
    out.append((A_MARK, 0, MARK_FRAMES))
    base(reg, out)
    out.append((A_MARK, 0, MARK_END))
    for entry, (n, back) in enumerate(todo):                           # the register stands at zero: the base readings left it there
        x = cells[n]["lut"]
        out.append(st.mark_write(entry))
        if not back:
            out.append((A_WRITE, reg["ONE"], x))
            out.append((A_EXPECT, reg["ONE"], SAYS_ONE | x))
            both_words(reg, out)
            out.append((A_READ, reg["COUNT"], 0))
        else:
            out.append((A_EXPECT, reg["ONE"], x))
            both_words(reg, out, held=0)
    base(reg, out)
    counter(reg, out)
    out.append((A_MARK, 0, MARK_FRAMES))
    base(reg, out)
    number(reg, out)
    out.append((A_MARK, 0, MARK_END))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out


def written(entries: list[dict], luts=range(LUTS)) -> list[int]:
    """The addresses in which the table has the cells at address 0 of these LUTs, in the LUTs' order."""
    return list(dict.fromkeys(entries[DEPTH * lut]["address"] for lut in luts))


def after_of(census: dict, fars: list[int]) -> dict[int, int]:
    """The address after each of these, by the census: where the second frame of a write lies."""
    lay, out = s2_2_shares.layout(census), {}
    for far in fars:
        out[far] = s2_2_shares.register_after(lay, far, 0)
        if out[far] is None or out[far] == far or out[far] not in lay["block0"]:
            raise ValueError(f"the census has no address of block type 0 after {far:#010x}")
    return out


def reads(census: dict, entries: list[dict], whole_of: set[int], deliver: bool) -> list[tuple[int, int]]:
    """A list of reads, in the census's order: the columns of the addresses `whole_of`, whole; and, where `deliver`,
    every read that delivers a frame with a cell."""
    with_cells = {e["address"] for e in entries}
    every, mine = [], set()
    for col in s2_2_shares.columns(s2_2_shares.layout(census)):
        for far, n in s2_2_shares.reads_of(col):
            every.append((far, n))
            if whole_of & set(col) or (deliver and with_cells & {far + j for j in range(n)}):
                mine.add((far, n))
    if (with_cells | whole_of) - {far + j for far, n in every for j in range(n)}:
        raise ValueError("a frame with cells, or a frame written, is no address of block type 0 of the census")
    return [r for r in every if r in mine]


def plan_as_loaded(member: str, design: dict, census: dict, table: dict) -> dict:
    """Everything a run of part 1 is given and held to."""
    loaded, entries = contents(member), entries_of(design, table)
    fars = written(entries)
    after = after_of(census, fars)
    rd = reads(census, entries, {e["address"] for e in entries} | set(after.values()), False)
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    acc = accesses_as_loaded(design)
    log = st9.planned_log(acc, design)
    states = [{"name": member, "turned_over": [], "writes": 0}]
    words = st.result_words(len(states), len(rd), len(log), 0)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"kind": AS_LOADED, "member": member, "loaded": loaded, "cells": [], "states": states, "reads": rd, "entries": acc, "log": log,
            "may_write": st9.may_write(acc, design), "acc": st9.acc_words(acc, design), "writes": 0, "schedule": [], "write_list": [], "wblk": [],
            "write": [], "turned_alone": turned_alone(),
            "hdr": 64 + st.FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * st.REGS + len(states) * len(rd), "result_words": words}


def plan(index: int, design: dict, census: dict, table: dict) -> dict:
    """Everything run `index` of part 2 is given and held to: its cells, its states, the list of accesses, the list of
    reads, the write block."""
    member, luts = of_run(index)
    loaded, entries = contents(member), entries_of(design, table)
    cells = cells_of(entries, luts, loaded)
    fars = written(entries, luts)
    after = after_of(census, fars)
    of_column = {far: i for i, col in enumerate(s2_2_shares.columns(s2_2_shares.layout(census))) for far in col}
    places = []
    for far in fars:
        for word in sorted({c["word"] for c in cells if c["address"] == far}):
            places.append((far, word, sum(1 << c["bit"] for c in cells if (c["address"], c["word"]) == (far, word))))
    todo = schedule(cells)
    wlist = [(cells[n]["address"], cells[n]["flip"]) for n, _ in todo]
    block = st.write_block(fars, places, wlist)
    acc = accesses_turns(design, cells)
    writes = st.n_writes(acc)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    rd = reads(census, entries, set(fars) | set(after.values()), True)
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    states = [{"name": STATES[0], "turned_over": [], "writes": 0}, {"name": STATES[1], "turned_over": [], "writes": writes}]
    log = st9.planned_log(acc, design)
    words = st.result_words(len(states), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"kind": TURNS, "run": index, "runs": RUNS, "member": member, "luts": luts, "loaded": loaded, "cells": cells, "states": states, "reads": rd,
            "entries": acc, "log": log, "may_write": st9.may_write(acc, design), "acc": st9.acc_words(acc, design), "writes": writes, "schedule": todo,
            "write_list": wlist, "wblk": block,
            "write": [{"address": far, "next": after[far], "next_in_another_column": of_column[after[far]] != of_column[far]} for far in fars],
            "hdr": 64 + st.FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * st.REGS + len(states) * len(rd) + st.WRITE_RECORDS * writes, "result_words": words}


def main(argv: list[str]) -> int:
    design, census, table = (json.loads(p.read_text()) for p in (DESIGN, s2_2_shares.CENSUS, TABLE))
    for member in MEMBERS:
        p = plan_as_loaded(member, design, census, table)
        print(f"{set_of(member)}: no write, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads, may write {p['may_write']:#010x}, "
              f"{p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
    for index in range(RUNS):
        p = plan(index, design, census, table)
        print(f"{set_name(index)}: {p['member']}, LUTs {p['luts'][0]} to {p['luts'][-1]}, {p['writes']} writes, {len(p['entries'])} entries ({len(p['log'])} accesses), "
              f"{len(p['reads'])} reads a state, may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
        for w in p["write"]:
            there = [c for c in p["cells"] if c["address"] == w["address"]]
            print(f"  {w['address']:#010x}, {w['next']:#010x} after it" + (" — in another column" if w["next_in_another_column"] else "") + ": "
                  + ", ".join(f"{name} at words {sorted({c['word'] for c in there if c['name'] == name})}" for name in dict.fromkeys(c["name"] for c in there)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
