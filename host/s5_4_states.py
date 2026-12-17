#!/usr/bin/env python3
"""S5.4: what a run of stage 10 is given — docs/s5_plan.md, sections 5, 18 and 19.

    s5_4_states.py                 prints the fourteen runs: the cells, the frames, and how large each result is

The design is the member w16 of the family s5a (pl/s5a/design.json): 512 ordinary LUTs at 128 SLICEL sites, each
loaded with a word of its own. What a LUT holds comes with the bitstream, and the design has no way to change it:
user logic can only read. S5.2 found by reading which bit of which frame is which cell of which LUT
(evidence/s5_2_17A6/table.json), and S5.3 read that member whole.

**The question** is S4.3's, asked of ordinary LUTs: is each bit S5.2 located the cell — turned over by a write and
turned back by a second, as the design reads it?

**The runs**, by a rule fixed here before anything was sent.

  * Runs 0 to 7 have site 0 of the design whole: 256 cells. The frames in which the table has them, by address; in a
    frame the words, the lower first; a run is one word of one frame, every cell the table has there, in the order
    of the cells' numbers (64 x LUT + address).
  * Runs 8 to 13 have sites 1 to 22: with site 0 these are one site of each of the 23 columns the design uses. Four
    sites a run, the last run two. One cell of each of the four LUTs of a site: site i, LUT k of it (from 0),
      - the frame is the (i mod 4)-th of the four in which the table has the site's cells, by address, so that a site is
        written in one address;
      - of the LUT's cells in that frame, by address in the LUT, the first from the i-th on — and round again — that
        w16 loads with (i + i div 4 + k) mod 2.

344 cells. No frame address, word or bit is written in this program: all come from the table and the census.

**A run** has three states. "The readings" are: each word of 32 outputs in which the run has LUTs, at all 64 addresses;
CHECK at each of the 64, which speaks for all 512 LUTs at once (its parity tells one cell turned over, whichever it
is); the counter twice. "The whole readings" are the same with all sixteen words: every one of the 32,768 cells.

  * *before*: the whole readings, the frames, the whole readings.
  * *the cells*: for each site of the run, its cells but the last: a write that turns the bit over, the readings, a
    write that turns it back, the readings. Then **the last cell of every site** turned over, one write after the
    other, the readings after each, the whole readings after the last; **the frames, read while those cells stand
    turned over**, one in each frame written; the whole readings.
  * *after*: each of those cells turned back, in the same order, the readings after each; after the last the whole
    readings, the frames, the whole readings.

So the frame whose bit is turned over never has a second bit turned over, and the only writes of the list of accesses are
of the two registers that select what is read.

**The block**: the run's addresses, for each the words in which its cells lie with a mask of just those bits, and
the write list.

**The list of reads**: the columns of the frames written whole, and the column of the address after a frame written
where that is another one, since the second frame of a write lies there; and of the 92 reads that deliver a frame with a
cell (S5.2's) a share: every eighth, or sixth in runs 8 to 13, from the run's place on. So over the eight runs, and
again over the six, every frame with a cell is read in all three states.
The result has no room for all of them in every run. What a run does not see in a frame it sees through the design:
the whole readings."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s5_states as s5  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES  # noqa: E402
from s5_5_states import flip_of, schedule  # noqa: E402

DESIGN = s5.DESIGN
MEMBER = s5.CONFIRMS                                                # w16: read whole in S5.3
TABLE = ROOT / "evidence" / "s5_2_17A6" / "table.json"                # what S5.2 found: which bit is which cell of which LUT
KIND = "ordinary LUTs"
LUTS_A_SITE, DEPTH = 4, s5.DEPTH
SITES = 23                                                            # one of every column the design uses; site 0 whole
SITES_A_RUN = 4
WHOLE_SITE_RUNS, OTHER_RUNS = 8, 6
RUNS = WHOLE_SITE_RUNS + OTHER_RUNS
STATES = ("before", "the cells", "after")


def set_name(run: int) -> str:
    if isinstance(run, bool) or not isinstance(run, int) or not 0 <= run < RUNS:
        raise ValueError(f"S5.4 has no run {run!r}")
    return f"s5_4r{run}"


def entries_of(table: dict) -> list[dict]:
    """The 32,768 cells with their places, in the order of the cells' numbers. A table that does not have every cell of
    every LUT once, each at a place of its own, is refused."""
    luts = table.get("luts") or []
    if [t.get("lut") for t in luts] != list(range(s5.LUTS)):
        raise ValueError(f"the table is not of the LUTs 0 to {s5.LUTS - 1}, in order")
    out, seen = [], set()
    for t in luts:
        if len(t["places"]) != DEPTH or t["site"] != luts[t["lut"] // LUTS_A_SITE * LUTS_A_SITE]["site"]:
            raise ValueError(f"the table has {len(t['places'])} places for LUT {t['lut']} at {t['site']}")
        for a, (far, word, bit) in enumerate(t["places"]):
            place = (int(far, 16), word, bit)
            if not 0 <= word < st.FRAME_WORDS or not 0 <= bit < 32 or place in seen:
                raise ValueError(f"cell {a} of LUT {t['lut']} is at {far}/{word}/{bit}: no place of a frame, or one the table has twice")
            seen.add(place)
            out.append({"cell": DEPTH * t["lut"] + a, "lut": t["lut"], "lut_address": a, "site": t["lut"] // LUTS_A_SITE, "name": t["site"], "position": t["position"],
                        "address": place[0], "word": word, "bit": bit, "inverted": a in t["inverted"]})
    return out


def cells_of(entries: list[dict], words) -> list[list[dict]]:
    """The cells of every run by the rule, each with what the member loads it with and what its bit then reads."""
    def whole(e: dict) -> dict:
        value = words[e["lut"]] >> e["lut_address"] & 1
        return dict(e, loaded=value, bit_before=value ^ int(e["inverted"]), flip=flip_of(e))

    of_site: dict[int, list[dict]] = {}
    for e in entries:
        of_site.setdefault(e["site"], []).append(e)
    runs: list[list[dict]] = [[whole(e) for e in of_site[0] if (e["address"], e["word"]) == at] for at in sorted({(e["address"], e["word"]) for e in of_site[0]})]
    if len(runs) != WHOLE_SITE_RUNS:
        raise ValueError(f"the table has the cells of {of_site[0][0]['name']} in {len(runs)} words of frames, not {WHOLE_SITE_RUNS}")
    runs += [[] for _ in range(OTHER_RUNS)]
    for i in range(1, SITES):
        frames = sorted({e["address"] for e in of_site[i]})
        if len(frames) != 4:
            raise ValueError(f"the table has the cells of {of_site[i][0]['name']} in {len(frames)} frames, not four")
        for k in range(LUTS_A_SITE):
            there = [e for e in of_site[i] if e["lut"] % LUTS_A_SITE == k and e["address"] == frames[i % 4]]
            value = (i + i // 4 + k) % 2
            turn = [there[(i + j) % len(there)] for j in range(len(there))]
            cell = next((e for e in turn if words[e["lut"]] >> e["lut_address"] & 1 == value), None)
            if cell is None:
                raise ValueError(f"LUT {LUTS_A_SITE * i + k} has no cell loaded with {value} in the frame {frames[i % 4]:#010x}")
            runs[WHOLE_SITE_RUNS + (i - 1) // SITES_A_RUN].append(whole(cell))
    return runs


def turned(words, cells: list[dict]) -> list[int]:
    """What the LUTs hold with these cells turned over."""
    out = list(words)
    for c in cells:
        out[c["lut"]] ^= 1 << c["lut_address"]
    return out


def checks_of(words) -> list[int]:
    """What CHECK reads at each of the 64 addresses: `s5_states.check_of`, all addresses at once — a run asks for it after
    every write, and one address after the other that was half of the time its set took to make."""
    some, every, parity = 0, (1 << DEPTH) - 1, 0
    for w in words:
        some, every, parity = some | w, every & w, parity ^ w
    return [some >> a & 1 | (every >> a & 1) << 1 | (parity >> a & 1) << 2 for a in range(DEPTH)]


def accesses(design: dict, cells: list[dict], loaded) -> list[tuple[int, int, int]]:
    """The list of accesses of a run: (kind, address, value) an entry, the marks with address 0."""
    reg, todo = st9.registers(design), schedule(cells)
    mine = sorted({c["lut"] // s5.WORD_LUTS for c in cells})
    out: list[tuple[int, int, int]] = []
    over: list[int] = []                                               # the cells that stand turned over

    def readings(of=range(s5.WORDS)) -> None:
        hold = turned(loaded, [cells[n] for n in over])
        check = checks_of(hold)
        for w in of:
            out.append((A_WRITE, reg["WORD"], w))
            out.append((A_EXPECT, reg["WORD"], w))
            for a in range(DEPTH):
                out.append((A_WRITE, reg["LUT_ADDR"], a))
                out.append((A_EXPECT, reg["LUT_DATA"], s5.outputs(hold, w, a)))
                if w == of[0]:
                    out.append((A_EXPECT, reg["CHECK"], check[a]))
        out.append((A_READ, reg["COUNT"], 0))
        out.append((A_READ, reg["COUNT"], 0))

    def state(first: int, beyond: int) -> None:
        """The writes of a state, the readings after each but the last, and its frames between two whole readings."""
        for entry in range(first, beyond):
            n, back = todo[entry]
            out.append(st.mark_write(entry))
            over.remove(n) if back else over.append(n)
            if entry + 1 < beyond:
                readings(mine)
        readings()
        out.append((A_MARK, 0, MARK_FRAMES))
        readings()
        out.append((A_MARK, 0, MARK_END))

    first_back = len(todo) - len({c["site"] for c in cells})           # from this entry on: the last cell of every site turned back
    state(0, 0)
    state(0, first_back)
    state(first_back, len(todo))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out


def reads(index: int, census: dict, entries: list[dict], written: list[int], after: list[int]) -> list[tuple[int, int]]:
    """The list of reads of a run, in the census's order."""
    with_cells, touched = {e["address"] for e in entries}, set(written) | set(after)
    every, whole, deliver = [], set(), []
    for col in s2_2_shares.columns(s2_2_shares.layout(census)):
        for far, n in s2_2_shares.reads_of(col):
            every.append((far, n))
            if touched & set(col):
                whole.add((far, n))
            if with_cells & {far + j for j in range(n)}:
                deliver.append((far, n))
    if (with_cells | touched) - {far + j for far, n in every for j in range(n)}:
        raise ValueError("a frame with cells, or a frame written, is no address of block type 0 of the census")
    at, of = (index, WHOLE_SITE_RUNS) if index < WHOLE_SITE_RUNS else (index - WHOLE_SITE_RUNS, OTHER_RUNS)
    mine = whole | set(deliver[at::of])
    return [r for r in every if r in mine]


def plan(index: int, design: dict, census: dict, table: dict) -> dict:
    """Everything run `index` is given and held to: its cells, its states, the list of accesses, the list of reads,
    the write block."""
    set_name(index)
    loaded, entries = s5.contents(MEMBER), entries_of(table)
    cells = cells_of(entries, loaded)[index]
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
    acc = accesses(design, cells, loaded)
    writes = st.n_writes(acc)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    rd = reads(index, census, entries, fars, list(after.values()))
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    n_back = len({c["site"] for c in cells})
    standing = [n for n, back in todo if back][-n_back:]               # the cells that stand turned over while state 1's frames are read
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
    design, census, table = (json.loads(p.read_text()) for p in (DESIGN, s2_2_shares.CENSUS, TABLE))
    for index in range(RUNS):
        p = plan(index, design, census, table)
        print(f"{set_name(index)}: {len(p['cells'])} cells, {p['writes']} writes, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, "
              f"may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
        for w in p["write"]:
            there = [c for c in p["cells"] if c["address"] == w["address"]]
            print(f"  {w['address']:#010x}, {w['next']:#010x} after it" + (" — in another column" if w["next_in_another_column"] else "") + f": {there[0]['name']}, "
                  + (", ".join(f"{c['position']} address {c['lut_address']} (loaded with {c['loaded']}) at {c['word']}/{c['bit']}" for c in there) if len(there) <= LUTS_A_SITE
                     else f"{len(there)} cells of word {there[0]['word']}, {sum(c['loaded'] for c in there)} of them loaded with one"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
