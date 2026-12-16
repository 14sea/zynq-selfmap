#!/usr/bin/env python3
"""S5.5: what a run of stage 10 is given — docs/s5_plan.md, sections 6 and 16.

    s5_5_states.py                 prints the three runs: the sites, the cells, the frames, and how large each result is

The design is s2b as S2.5 loaded it (pl/s2b/design.json): LUT RAM at 110 sites, four memories of 64 at each, every
memory loaded with a word of its own. S2.5 found by reading which bit of which frame is which cell of which site.

**The question** is S4.3's, asked at other sites: is each bit S2.5 located the cell — turned over by a write and
turned back by a second, as the design reads it, with no write by user logic?

**The sites**, in the order of the number their column has in their names: the one site of every column of sites of
which the design has just one, and of the one column it has whole the site the plan names. Eleven; a run takes four
of them in this order, the last run three. So the columns numbered 10 and 12, where S2.5's prediction failed and its
answer rests on reading alone, are the first two.

**The cells**, one of each memory of a site, by a rule fixed before anything was sent. Site number i of the eleven,
from 0, memory k:

  * the frame is the (i mod 4)-th of the four in which S2.5's map has the site's cells, by address. All four of a
    site's cells are in that frame, so that a site is written in one address;
  * of the memory's cells in that frame, in the order of their addresses in the RAM, the first from the i-th on — and
    round again — that the design loads with (i + i div 4 + k) mod 2.

So for every memory both values and all four frames occur, and three of the four frames with both values. No frame address, word or bit is written in this program:
all come from the stored map and the census.

**A run** has three states, as S4.3's. "The readings" are: each site of the run read cell by cell, 64 addresses,
through the site register; what CHECK says over all 110 sites at each of the 64 addresses; the count of writes, which
stays zero; the counter twice. Each is held by the prober to what it must be (A_EXPECT) but the counter.

  * *before*: the readings, the frames, the readings.
  * *the cells*: the readings. Then for each site, its cells but the last: a write that turns the bit over, the
    readings, a write that turns it back, the readings. Then **the last cell of every site** turned over, one write
    after the other, the readings after each; **the frames, read while those cells stand turned over**, one in each
    frame written; the readings.
  * *after*: the readings; each of those cells turned back, in the same order, the readings after each; the frames;
    the readings.

**User logic may not write the RAM**: the word that says what a run may write names the site register and the
address register, and not the data register. The prober refuses anything else.

**The block**: the run's addresses, for each the words in which its chosen cells lie with a mask of just those bits,
and the write list.

**The list of reads**: of every column of block type 0 in which the map has cells the reads that deliver them, so that
all 28,160 cells are seen in every state; the columns of the frames written whole; and the column of the address
after a frame written where that is another one — the second frame of such a write is a frame of that column, sent
as read."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s2_5_states as s25  # noqa: E402
import s4_1_states as st  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES  # noqa: E402

DESIGN = s25.DESIGN
RAM_MAP = ROOT / "evidence" / "s2_5b_17A6" / "ram_map.json"          # what S2.5 found: which bit is which cell of which site
KIND = "sites"
OF_THE_WHOLE_COLUMN = "SLICE_X16Y80"                                 # the site of the column s2b has whole (docs/s5_plan.md, section 6)
SITES_A_RUN = 4
RUNS = 3
STATES = ("before", "the cells", "after")
MEMORIES, DEPTH = s25.MEMORIES, s25.DEPTH


def set_name(run: int) -> str:
    if isinstance(run, bool) or not isinstance(run, int) or not 0 <= run < RUNS:
        raise ValueError(f"S5.5 has no run {run!r}")
    return f"s5_5r{run}"


def sites_of(design: dict) -> list[dict]:
    """The sites of the step in its order: {"site": number in the design, "name": ...}."""
    by_column: dict[int, list[dict]] = {}
    for s in design["ram"]["sites"]:
        m = re.fullmatch(r"SLICE_X(\d+)Y(\d+)", s["name"])
        if not m:
            raise ValueError(f"the design's record has a site named {s['name']!r}")
        by_column.setdefault(int(m.group(1)), []).append({"site": s["site"], "name": s["name"]})
    out = []
    for x in sorted(by_column):
        there = by_column[x]
        if len(there) > 1:
            there = [s for s in there if s["name"] == OF_THE_WHOLE_COLUMN]
            if len(there) != 1:
                raise ValueError(f"the design has several sites in column {x}, and {OF_THE_WHOLE_COLUMN} is not one of them")
        out += there
    return out


def entries_of(ram_map: dict, sites: int) -> list[dict]:
    """The entries of S2.5's map, each with its place taken apart. A map that does not have every cell of every site
    once, each at a place of its own, is refused."""
    st.frames_of(ram_map)                                              # no entries, or an address that is none: refused
    out, seen, places = [], set(), set()
    for e in ram_map["entries"]:
        who = (e.get("site"), e.get("memory"), e.get("ram_address"))
        far, word, bit = e["address"].split("/")
        place = (int(far, 16), int(word), int(bit))
        if (any(isinstance(x, bool) or not isinstance(x, int) for x in who) or not 0 <= who[0] < sites or not 0 <= who[1] < MEMORIES or not 0 <= who[2] < DEPTH
                or e.get("cell") != DEPTH * who[1] + who[2] or not isinstance(e.get("inverted"), bool)):
            raise ValueError(f"an entry of the stored map is of no cell of the design: {e}")
        if place[1] >= st.FRAME_WORDS or place[2] >= 32:
            raise ValueError(f"an entry of the stored map is at no place of a frame: {e['address']!r}")
        if who in seen or place in places:
            raise ValueError(f"the stored map has a cell or a place twice: {who} at {e['address']}")
        seen.add(who); places.add(place)
        out.append({"site": who[0], "memory": who[1], "ram_address": who[2], "address": place[0], "word": place[1], "bit": place[2], "inverted": e["inverted"]})
    if len(out) != sites * MEMORIES * DEPTH:
        raise ValueError(f"the stored map has {len(out)} cells; the design has {sites * MEMORIES * DEPTH}")
    return out


def cells_of(design: dict, entries: list[dict]) -> list[dict]:
    """The cells of the step by the rule, site after site, memory after memory: each with its site, its place, what
    the design loads it with and what its bit then reads."""
    words = s25.loaded(design)
    out = []
    for i, site in enumerate(sites_of(design)):
        mine = [e for e in entries if e["site"] == site["site"]]
        frames = sorted({e["address"] for e in mine})
        if len(frames) != 4:
            raise ValueError(f"the stored map has the cells of {site['name']} in {len(frames)} frames, not four")
        for k in range(MEMORIES):
            there = sorted((e for e in mine if e["memory"] == k and e["address"] == frames[i % 4]), key=lambda e: e["ram_address"])
            value = (i + i // 4 + k) % 2
            turn = [there[(i + j) % len(there)] for j in range(len(there))]
            cell = next((e for e in turn if words[e["site"]][k] >> e["ram_address"] & 1 == value), None)
            if cell is None:
                raise ValueError(f"memory {k} of {site['name']} has no cell loaded with {value} in the frame {frames[i % 4]:#010x}")
            out.append(dict(cell, name=site["name"], order=i, loaded=value, bit_before=value ^ int(cell["inverted"])))
    return out


def flip_of(cell: dict) -> int:
    return cell["word"] << 8 | cell["bit"]


def turned(words: list[list[int]], cells: list[dict]) -> list[list[int]]:
    """What the sites hold with these cells turned over."""
    out = [list(w) for w in words]
    for c in cells:
        out[c["site"]][c["memory"]] ^= 1 << c["ram_address"]
    return out


def outputs(site_words: list[int], a: int) -> int:
    """What RAM_DATA reads of a site at an address: bit k from memory k."""
    return sum((site_words[k] >> a & 1) << k for k in range(MEMORIES))


def schedule(cells: list[dict]) -> list[tuple[int, bool]]:
    """The writes of a run in order: (which cell of the run, whether it turns the cell back). The cells but the last of
    each site, over and back; the last of every site over; those back."""
    last = [n for n, c in enumerate(cells) if n + 1 == len(cells) or cells[n + 1]["site"] != c["site"]]
    out = []
    for n in range(len(cells)):
        if n not in last:
            out += [(n, False), (n, True)]
    return out + [(n, False) for n in last] + [(n, True) for n in last]


def accesses(design: dict, cells: list[dict]) -> list[tuple[int, int, int]]:
    """The list of accesses of a run: (kind, address, value) an entry, the marks with address 0."""
    reg, loaded = st9.registers(design), s25.loaded(design)
    sites = list(dict.fromkeys(c["site"] for c in cells))
    out: list[tuple[int, int, int]] = []
    over: list[int] = []                                               # the cells that stand turned over

    def readings() -> None:
        hold = turned(loaded, [cells[n] for n in over])
        for s in sites:
            out.append((A_WRITE, reg["SITE"], s))
            out.append((A_EXPECT, reg["SITE"], s))
            for a in range(DEPTH):
                out.append((A_WRITE, reg["RAM_ADDR"], a))
                out.append((A_EXPECT, reg["RAM_DATA"], outputs(hold[s], a)))
        for a in range(DEPTH):
            out.append((A_WRITE, reg["RAM_ADDR"], a))
            out.append((A_EXPECT, reg["CHECK"], s25.check_of([outputs(w, a) for w in hold])))
        out.append((A_EXPECT, reg["WRITES"], 0))
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    def write(entry: int) -> None:
        n, back = todo[entry]
        out.append(st.mark_write(entry))
        over.remove(n) if back else over.append(n)
        readings()

    def frames() -> None:
        out.append((A_MARK, 0, MARK_FRAMES))
        readings()
        out.append((A_MARK, 0, MARK_END))

    todo = schedule(cells)
    first_back = len(todo) - len(sites)                                # from this entry on: the last cell of every site turned back
    readings()
    frames()
    readings()
    for entry in range(first_back):
        write(entry)
    frames()
    readings()
    for entry in range(first_back, len(todo)):
        write(entry)
    frames()
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out


def reads(census: dict, entries: list[dict], written: list[int], after: list[int]) -> list[tuple[int, int]]:
    """The list of reads of a run, in the census's order."""
    with_cells = {e["address"] for e in entries}
    lay = s2_2_shares.layout(census)
    out = []
    for col in s2_2_shares.columns(lay):
        whole = set(col) & (set(written) | set(after))
        out += [(far, n) for far, n in s2_2_shares.reads_of(col) if whole or with_cells & {far + j for j in range(n)}]
    if (with_cells | set(written) | set(after)) - {far + j for far, n in out for j in range(n)}:
        raise ValueError("a frame with cells, or a frame written, is no address of block type 0 of the census")
    return out


def plan(index: int, design: dict, census: dict, ram_map: dict) -> dict:
    """Everything run `index` is given and held to: its cells, its states, the list of accesses, the list of reads,
    the write block."""
    set_name(index)
    entries = entries_of(ram_map, len(design["ram"]["sites"]))
    every = cells_of(design, entries)
    sites = sites_of(design)
    if not (RUNS - 1) * SITES_A_RUN < len(sites) <= RUNS * SITES_A_RUN:
        raise ValueError(f"{len(sites)} sites are not {RUNS} runs of {SITES_A_RUN}")
    cells = [dict(c, flip=flip_of(c)) for c in every if c["order"] // SITES_A_RUN == index]
    lay = s2_2_shares.layout(census)
    fars = list(dict.fromkeys(c["address"] for c in cells))
    after = {}
    for far in fars:
        after[far] = s2_2_shares.register_after(lay, far, 0)
        if after[far] is None or after[far] == far or after[far] not in lay["block0"]:
            raise ValueError(f"the census has no address of block type 0 after {far:#010x}")
    of_column = {far: i for i, col in enumerate(s2_2_shares.columns(lay)) for far in col}
    places = []
    for far in fars:
        for word in sorted({c["word"] for c in cells if c["address"] == far}):
            places.append((far, word, sum(1 << c["bit"] for c in cells if (c["address"], c["word"]) == (far, word))))
    todo = schedule(cells)
    wlist = [(cells[n]["address"], cells[n]["flip"]) for n, _ in todo]
    block = st.write_block(fars, places, wlist)
    acc = accesses(design, cells)
    writes = st.n_writes(acc)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    rd = reads(census, entries, fars, list(after.values()))
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    standing = [n for n, back in todo if back][-len(set(c["site"] for c in cells)):]      # the cells that stand turned over while state 1's frames are read
    n_back = len(standing)
    states = [{"name": STATES[0], "turned_over": [], "writes": 0}, {"name": STATES[1], "turned_over": standing, "writes": writes - n_back},
              {"name": STATES[2], "turned_over": [], "writes": n_back}]
    log = st9.planned_log(acc, design)
    words = st.result_words(len(states), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"kind": KIND, "run": index, "runs": RUNS, "cells": cells, "states": states, "reads": rd, "entries": acc, "log": log,
            "may_write": st9.may_write(acc, design), "acc": st9.acc_words(acc, design), "writes": writes, "schedule": todo, "write_list": wlist, "wblk": block,
            "write": [{"address": far, "next": after[far], "next_in_another_column": of_column[after[far]] != of_column[far]} for far in fars],
            "hdr": 64 + st.FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * st.REGS + len(states) * len(rd) + st.WRITE_RECORDS * writes, "result_words": words}


def main(argv: list[str]) -> int:
    design, census, ram_map = (json.loads(p.read_text()) for p in (DESIGN, s2_2_shares.CENSUS, RAM_MAP))
    for index in range(RUNS):
        p = plan(index, design, census, ram_map)
        print(f"{set_name(index)}: {len(p['cells'])} cells, {p['writes']} writes, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, "
              f"may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
        for w in p["write"]:
            print(f"  {w['address']:#010x}, {w['next']:#010x} after it" + (" — in another column" if w["next_in_another_column"] else "") + ": "
                  + ", ".join(f"{c['name']} memory {c['memory']} address {c['ram_address']} (loaded with {c['loaded']}) at {c['word']}/{c['bit']}"
                              for c in p["cells"] if c["address"] == w["address"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
