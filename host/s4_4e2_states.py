#!/usr/bin/env python3
"""S4.4e, round 2: what a run of stage 10 is given — docs/s4_plan.md, sections 63, 64 and 69.

    s4_4e2_states.py               prints the runs of round 2: the frame, the word, the places, what each write names, and how large each result is

Round 1 (host/s4_4e_states.py) wrote the places of the shift registers that read as they are and have no other place
of their cell in the two frames a write reads back: all that the image as it was could go through. **Round 2 writes
the places round 1 left**, with an image that lets a write name bits of those two frames (prober/sm.h, the write
block's second form; host/s4_block2.py): at reading C a named bit is set down and not held.

**The runs**, numbered on from round 1's four, by a rule fixed before anything was built (section 63) and worked out
here from the stored map and the census — no address, word or bit is written in this program:

  * *the left-out places* (`left out`): the places that read as they are and that round 1's rule leaves out — in
    round 1's order of frames and words, a run for each word that has such places;
  * *the inverted places* (`inverted`): the frames in which the map has places that read an output inverted, in the
    order of their addresses; in a frame, the words, the lower first; in a word, the places in the order of their
    cells' numbers (and of their bits, where a cell has two places in a word).

**What a write names**, the tightest that lets it go through (section 63, point 10):

  * of a place that reads as it is: every other place of its cell that lies in the frame written or in the frame
    the census has after it;
  * of an inverted place: the place itself, and every other place of its cell in those two frames.

A write that names more than three bits cannot be made, and is refused here.

**A run** has the shape of a run of round 1, state for state and access for access (`s4_4e_states.accesses`): the
base — 32 shifts of the part's value —, the places turned over and back one after the other, the frames read with the
last place turned over, and after. **Every place is flipped twice.** Where a place does not keep the first write, the
second is not a write back but the same thing asked a second time: its stream is built from a reading B that has the
place as it was.

**The block** is of the second form: the one address; one place whose bits may be flipped — the run's word, with a
mask of the bits written; the places whose bits may be named — for each word of the two frames in which a name lies, a
mask of the bits named there; the write list, each place's flip twice, each with its names.

**The parts** are round 1's. Round 2 is built for the registers all zero; whether it is made with the registers all
one is decided when that part is read (section 64, point 12), and the program takes either value.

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
import s4_4c_states as stc  # noqa: E402
import s4_4e_states as ste  # noqa: E402
import s4_block2 as b2  # noqa: E402

LEFT_OUT, INVERTED = "left out", "inverted"
KINDS = (LEFT_OUT, INVERTED)
ROUND = 2
PARTS = (ste.ZERO,)                                    # the parts round 2 is built for (section 64, point 12)


def runs(census: dict, srl_map: dict) -> list[dict]:
    """The runs of round 2, numbered on from round 1's: for each, its kind, the address written, the word of the
    frame, the places written — each with its cell, its flip, the other places of its cell and the bits its writes
    name — the mask of the bits written, the address the census has after the one written, and, where that address
    is in another column than the registers' places, that column."""
    first = ste.runs(census, srl_map)                     # round 1's runs: a map that is none is refused there
    by_cell = stc.places_of(srl_map)
    column = st.column_of(census, st.frames_of(srl_map))
    lay = s2_2_shares.layout(census)
    cols = s2_2_shares.columns(lay)
    out: list[dict] = []

    def named(p: dict, far: int, after: int) -> list[dict]:
        """The places a write of `p` names, each with the word it has in the two frames of the stream."""
        there = ([p] if p["inverted"] else []) + [q for q in by_cell[p["cell"]] if q is not p and q["address"] in (far, after)]
        if len(there) > b2.MAX_NAMES:
            raise ValueError(f"a write of the place {far:#010x}/{p['word']}/{p['bit']} would name {len(there)} bits; a write names at most {b2.MAX_NAMES}")
        return [dict(q, word_of_the_two_frames=q["word"] if q["address"] == far else b2.second(q["word"])) for q in there]

    def a_run(kind: str, far: int, word: int, after: int, beyond, places: list[dict]) -> dict:
        taken = []
        for p in places:
            names = named(p, far, after)
            taken.append(dict(p, flip=b2.bit_of(p["word"], p["bit"]), others=[q for q in by_cell[p["cell"]] if q is not p], names=names,
                              named=tuple(sorted(b2.bit_of(q["word_of_the_two_frames"], q["bit"]) for q in names))))
        return {"run": len(first) + len(out), "kind": kind, "address": far, "word": word, "places": taken, "left_out": [],
                "mask": sum(1 << p["bit"] for p in taken), "next": after, "column_after": beyond}

    for r in first:                                       # the places round 1 left out: every one has another place of its cell in the two frames
        if r["left_out"]:
            out.append(a_run(LEFT_OUT, r["address"], r["word"], r["next"], r["column_after"],
                             [next(q for q in by_cell[p["cell"]] if (q["address"], q["word"], q["bit"]) == (p["address"], p["word"], p["bit"])) for p in r["left_out"]]))
    inverted = sorted({p["address"] for places in by_cell.values() for p in places if p["inverted"]})
    for far in inverted:
        after = s2_2_shares.register_after(lay, far, 0)
        if after is None or after == far or after not in lay["block0"]:
            raise ValueError(f"the census has no address of block type 0 after {far:#010x}")
        beyond = None if after in column else next(c for c in cols if after in c)
        there = sorted((p for places in by_cell.values() for p in places if p["address"] == far and p["inverted"]), key=lambda p: (p["cell"], p["word"], p["bit"]))
        for word in sorted({p["word"] for p in there}):
            out.append(a_run(INVERTED, far, word, after, beyond, [p for p in there if p["word"] == word]))
    return out


def every_place(census: dict, srl_map: dict) -> dict:
    """Every place of the stored map, and the run of which round writes it: {(address, word, bit): (round, run)}. Every
    place must be written by exactly one run of the two rounds; a map of which that is not so is refused."""
    by: dict[tuple[int, int, int], tuple[int, int]] = {}
    for rnd, every in ((1, ste.runs(census, srl_map)), (ROUND, runs(census, srl_map))):
        for r in every:
            for p in r["places"]:
                at = (p["address"], p["word"], p["bit"])
                if at in by:
                    raise ValueError(f"the place {at[0]:#010x}/{at[1]}/{at[2]} is written by two runs")
                by[at] = (rnd, r["run"])
    have = {(p["address"], p["word"], p["bit"]) for places in stc.places_of(srl_map).values() for p in places}
    if set(by) != have:
        raise ValueError(f"{len(have - set(by))} place(s) of the stored map are written by no run of either round")
    return by


def plan(part: str, index: int, design: dict, census: dict, ram_map: dict, srl_map: dict) -> dict:
    """Everything run `index` of round 2 is given and held to: its places, its states, the list of accesses, the list
    of reads, the write block. The index is the run's number, which goes on from round 1's. (A part that is none is
    refused where its list of accesses is made.)"""
    every = runs(census, srl_map)
    by_number = {r["run"]: r for r in every}
    if not isinstance(index, int) or index not in by_number:                 # (True and False are 1 and 0: no run of round 2)
        raise ValueError(f"round 2 has the runs {min(by_number)} to {max(by_number)}; {index!r} is none of them")
    run = by_number[index]
    far = run["address"]
    value = ste.VALUE[part] if part in ste.PARTS else None
    entries = ste.accesses(part, design, len(run["places"]))
    rd = ste.reads(census, ram_map, srl_map, run)
    log = st9.planned_log(entries, design)
    writes = st.n_writes(entries)
    wlist = [(far, p["flip"], p["named"]) for p in run["places"] for _ in range(2)]
    masks: dict[int, int] = {}                             # the bits named, by the word of the two frames they lie in
    for p in run["places"]:
        for name in p["named"]:
            masks[name >> 8] = masks.get(name >> 8, 0) | 1 << (name & 0xFF)
    may_be_named = [(far, word, mask) for word, mask in sorted(masks.items())]
    block = b2.write_block([far], [(far, run["word"], run["mask"])], may_be_named, wlist)
    if writes != len(wlist):
        raise ValueError(f"the list of accesses has {writes} writes and the write list {len(wlist)}")
    run_states = ste.states(part, run["places"])
    words = st.result_words(len(run_states), len(rd), len(log), writes)
    if words > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"part": part, "value": value, "round": ROUND, "kind": run["kind"], "run": index, "runs": len(every), "states": run_states, "reads": rd,
            "entries": entries, "log": log, "may_write": st9.may_write(entries, design), "acc": st9.acc_words(entries, design), "writes": writes,
            "write": {"address": far, "next": run["next"], "word": run["word"], "mask": run["mask"], "column_after": run["column_after"],
                      "may_be_named": may_be_named},
            "places": [dict(p, bit_before=value ^ int(p["inverted"])) for p in run["places"]], "left_out": [],
            "write_list": [(f, flip) for f, flip, _ in wlist], "names": [names for _, _, names in wlist], "wblk": block,
            "hdr": 64 + st.FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * st.REGS + len(run_states) * len(rd) + st.WRITE_RECORDS * writes,
            "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(st.DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    ram_map, srl_map = json.loads(st.RAM_MAP.read_text()), json.loads(st.SRL_MAP.read_text())
    for part in PARTS:
        for run in runs(census, srl_map):
            p = plan(part, run["run"], design, census, ram_map, srl_map)
            cells = [q["cell"] for q in p["places"]]
            n_names = sorted({len(q["named"]) for q in p["places"]})
            print(f"{ste.set_name(part, run['run'])}: the registers all {part}; {run['kind']}; {p['write']['address']:#010x} word {p['write']['word']}, {len(cells)} places "
                  f"(cells {cells[0]} to {cells[-1]}, {len(set(cells))} cells), each write naming {' or '.join(str(n) for n in n_names)} bit(s) — "
                  f"{len(p['write']['may_be_named'])} word(s) of the two frames hold names; {p['writes']} writes, {p['write']['next']:#010x} after it"
                  + (" — in the column after" if p["write"]["column_after"] else "")
                  + f"; {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state ({sum(n for _, n in p['reads'])} frames), "
                  f"may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes); "
                  f"the block has {len(p['wblk'])} words")
    by = every_place(census, srl_map)
    print(f"the two rounds write {len(by)} places: {sum(1 for r, _ in by.values() if r == 1)} in round 1, {sum(1 for r, _ in by.values() if r == ROUND)} in round 2")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
