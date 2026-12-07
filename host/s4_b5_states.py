#!/usr/bin/env python3
"""The run of the fours: what a run of stage 9 is given to ask where bit 5 of the status shows — docs/s4_plan.md,
sections 45 and 46.

    s4_b5_states.py                prints the run: its states, what is predicted of each, and how large the result is

The design is s2a, and the run is of the kind of S2.3's singles (host/s2_3_states.py, whose functions make the two
lists here and are not changed): the RAM is set **through the design**, by its own registers, its frames are read,
and the RAM is read back before and after. **No write of configuration memory is sent.**

**The question.** The stored runs have bit 5 a function of what a frame read holds (section 43), and they give, when
the differences between contents that do not raise it are combined, sets of four cells of the RAM that should leave a
frame "quiet" (section 45: candidate (d)). No stored run ever held such a frame. Does one raise bit 5?

**The sets** are taken from what the script of section 45 wrote (`after_the_table.json`: each a list of places of a
frame, word and bit), and the cells at those places in each frame from S2.3's map. No address, word, bit or cell is
written in this program.

**The states**, the RAM as the design holds it when the frames are read:

  * the base, all zero;
  * for every frame the map has cells in, in the order of the addresses, and every set, in the order of the file: the
    set's first cell (its cells in the order of their numbers), its first two, its first three, all four;
  * for every set of the first frame: the set with its last cell exchanged for the cell next above it in number among
    those of that frame;
  * all sets of the first frame at once — the cells an odd number of them have, which is all their cells where no two
    sets share one;
  * the first set of the first frame and the first set of the second at once;
  * all ones; all ones with the first set of the first frame cleared;
  * the base.

**What is predicted** is said frame by frame, from the places at which a frame's cells are other than zero:

  * *quiet* — the places are none, or all the map has in the frame (both stored: S2.3 and S4.3 read such frames), or
    what sets, or sets and all, give when combined: that is candidate (d);
  * *raised* — the places are fewer than four from a pattern said quiet: no two contents of a frame that did not raise
    the bit were ever fewer than four bits apart (section 43, point 4) — so if the pattern said quiet is quiet, this
    one is not;
  * anything else is not predicted, and a run with such a state is not made.

A read is predicted to be followed by bit 5 when a frame it delivers is predicted raised. A frame the map has no cell
in is as S2.3's singles read it in every state: they were quiet."""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402

KIND = "fours"
FOUND = ROOT / "evidence" / "bit5_candidate_d_2026-12-07" / "after_the_table.json"   # what the script of section 45 wrote: the sets, as places
RAM_MAP = ROOT / "evidence" / "s2_3_17A6_2026-11-23" / "ram_map.json"                 # what S2.3 found: which bit is which cell of the RAM
SET, NEAR = 4, 4                                       # cells of a set; fewer places than this from a quiet pattern: raised
FRAME_WORDS, WORD_BITS = 101, 32                       # the words of a frame, the bits of a word


def sets_of(found: dict) -> list[frozenset]:
    """The sets the file has, each the places of a frame — (word, bit) — at which its cells lie."""
    try:
        listed = found["C_remainders"]["the_cells_of_the_ram"]["every_four_as_places"]
    except (KeyError, TypeError):
        raise ValueError("the file of the sets does not have them where the script of section 45 writes them")
    out = []
    for places in listed if isinstance(listed, list) else []:
        s = frozenset((w, b) for w, b in places) if all(isinstance(p, list) and len(p) == 2 and all(isinstance(x, int) and not isinstance(x, bool) for x in p)
                                                         for p in places) else frozenset()
        if len(s) != SET or len(places) != SET:
            raise ValueError(f"a set of the file is not {SET} places of a frame")
        out.append(s)
    if not out or len(set(out)) != len(out):
        raise ValueError("the file has no set, or the same set twice")
    return out


def places_of(ram_map: dict) -> dict[int, dict[tuple[int, int], int]]:
    """Where the map has the cells: frame -> (word, bit) -> cell. Every cell once, at one place."""
    out: dict[int, dict[tuple[int, int], int]] = {}
    cells = set()
    for e in ram_map["entries"]:
        far, word, bit = e["address"].split("/")
        at = out.setdefault(int(far, 16), {})
        if not (0 <= int(word) < FRAME_WORDS and 0 <= int(bit) < WORD_BITS):
            raise ValueError(f"the map has a place that is no bit of a frame ({e['address']})")
        if (int(word), int(bit)) in at or e["cell"] in cells:
            raise ValueError("the map has a place or a cell twice")
        at[(int(word), int(bit))] = e["cell"]
        cells.add(e["cell"])
    if cells != set(range(st9.CELLS)):
        raise ValueError(f"the map does not have the {st9.CELLS} cells of the RAM, each once")
    return out


def fours(found: dict, ram_map: dict) -> list[dict]:
    """Every set in every frame: the frame, which set of the file, its cells in the order of their numbers."""
    at = places_of(ram_map)
    out = []
    for far in sorted(at):
        for k, places in enumerate(sets_of(found)):
            if not places <= set(at[far]):
                raise ValueError(f"a set of the file has a place that is no cell of the map in {far:#010x}")
            out.append({"frame": far, "set": k, "cells": sorted(at[far][p] for p in places)})
    return out


def ram_with(cells, ram: list[int] | None = None) -> list[int]:
    """The RAM with these cells turned over — from all zero, or from the RAM given."""
    out = list(st9.base() if ram is None else ram)
    for n in cells:
        out[n % st9.DEPTH] ^= 1 << (n // st9.DEPTH)
    return out


def ones() -> list[int]:
    return [2 ** st9.MEMORIES - 1] * st9.DEPTH


def together(*lists) -> list[int]:
    """The cells an odd number of the lists have, in the order of their numbers: what the RAM holds otherwise when each
    list's cells are turned over in turn."""
    out: set[int] = set()
    for cells in lists:
        out ^= set(cells)
    return sorted(out)


def exchanged(four: dict, at: dict[tuple[int, int], int]) -> list[int]:
    """A set with its last cell exchanged for the cell next above it in number among those of its frame."""
    above = sorted(n for n in at.values() if n > four["cells"][-1])
    if not above:
        raise ValueError(f"the frame {four['frame']:#010x} has no cell above the last of a set: nothing to exchange it for")
    return four["cells"][:-1] + [above[0]]


def states(found: dict, ram_map: dict) -> list[dict]:
    """The states of the run, each with what it is."""
    at = places_of(ram_map)
    every = fours(found, ram_map)
    frames = sorted(at)
    first = [f for f in every if f["frame"] == frames[0]]
    if len(frames) < 2:
        raise ValueError("the map has cells in one frame only: the run asks two frames at once")
    out = [{"name": "base", "kind": "base", "cells": [], "ram": st9.base()}]
    for f in every:
        for n in range(1, SET + 1):
            out.append({"name": f"{f['frame']:#010x}, set {f['set']}: {n} of {SET}", "kind": "set" if n == SET else "part of a set",
                        "cells": f["cells"][:n], "ram": ram_with(f["cells"][:n])})
    for f in first:
        cells = exchanged(f, at[f["frame"]])
        out.append({"name": f"{f['frame']:#010x}, set {f['set']} with its last cell exchanged", "kind": "exchanged", "cells": cells, "ram": ram_with(cells)})
    cells = together(*(f["cells"] for f in first))
    out.append({"name": f"{frames[0]:#010x}, all its sets at once", "kind": "sets", "cells": cells, "ram": ram_with(cells)})
    second = next(f for f in every if f["frame"] == frames[1])
    cells = together(first[0]["cells"], second["cells"])
    out.append({"name": f"{frames[0]:#010x} and {frames[1]:#010x}, the first set of each", "kind": "sets", "cells": cells, "ram": ram_with(cells)})
    out.append({"name": "all ones", "kind": "ones", "cells": list(range(st9.CELLS)), "ram": ones()})
    out.append({"name": f"all ones, {frames[0]:#010x}'s first set cleared", "kind": "set from ones",
                "cells": sorted(set(range(st9.CELLS)) - set(first[0]["cells"])), "ram": ram_with(first[0]["cells"], ones())})
    out.append({"name": "base", "kind": "base", "cells": [], "ram": st9.base()})
    return out


def quiet_patterns(found: dict, at: dict[tuple[int, int], int]) -> dict[frozenset, str]:
    """The patterns of a frame's places that are said quiet, each with why: stored, or candidate (d)."""
    gens = sets_of(found) + [frozenset(at)]
    out: dict[frozenset, str] = {}
    for r in range(len(gens) + 1):
        for combo in itertools.combinations(range(len(gens)), r):
            p: frozenset = frozenset()
            for k in combo:
                p = p ^ gens[k]
            out.setdefault(p, "stored" if combo in ((), (len(gens) - 1,)) else "candidate (d)")
    return out


def predicted_of_frame(ram: list[int], found: dict, at: dict[tuple[int, int], int]) -> dict:
    """What is predicted of one frame under a RAM: quiet or raised, and why. A pattern that is neither said quiet nor
    fewer than four places from one that is, is not predicted: ValueError."""
    here = frozenset(p for p, n in at.items() if st9.cell(ram, n))
    quiet = quiet_patterns(found, at)
    if here in quiet:
        return {"raised": False, "why": quiet[here], "places_other_than_zero": len(here)}
    off = min(len(here ^ q) for q in quiet)
    if off >= NEAR:
        raise ValueError(f"a frame with {len(here)} of its cells set is {off} places from every pattern said quiet: nothing is predicted of it")
    return {"raised": True, "why": f"{off} place(s) from a pattern said quiet", "places_other_than_zero": len(here)}


def predicted(sts: list[dict], reads: list[tuple[int, int]], found: dict, ram_map: dict) -> list[dict]:
    """For every state: what is predicted of each frame the map has cells in, and of each read — whether bit 5 shows
    after it."""
    at = places_of(ram_map)
    delivered = {far + j for far, n in reads for j in range(n)}
    if not set(at) <= delivered:
        raise ValueError("the reads do not deliver every frame the map has cells in")
    out = []
    for s in sts:
        frames = {far: predicted_of_frame(s["ram"], found, at[far]) for far in sorted(at)}
        out.append({"frames": {f"{far:#010x}": v for far, v in frames.items()},
                    "reads": [any(frames[far + j]["raised"] for j in range(n) if far + j in frames) for far, n in reads]})
    return out


def plan(kind: str, share: int | None, known: dict, census: dict, candidates: dict) -> dict:
    """Everything the run is given and held to: its states, the two lists, and what is predicted. `known`: the facts
    of the design and, under "fours" and "ram_map", the file of the sets and S2.3's map."""
    if kind != KIND or share is not None:
        raise ValueError(f"the run of the fours is one run, of the kind {KIND!r}")
    if not isinstance(known, dict) or "fours" not in known or "ram_map" not in known:
        raise ValueError("the file of the sets and the map of the RAM were not given")
    sts = states(known["fours"], known["ram_map"])
    reads = st9.candidate_reads(census, candidates)
    said = predicted(sts, reads, known["fours"], known["ram_map"])
    entries = st9.accesses(sts, known)
    log = st9.planned_log(entries, known)
    words = st9.result_words(len(sts), len(reads), len(log))
    if words > st9.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {st9.RESULT_MAX_WORDS}")
    return {"kind": kind, "share": None, "states": sts, "reads": reads, "entries": entries, "log": log,
            "may_write": st9.may_write(entries, known), "result_words": words, "predicted": said}


def main(argv: list[str]) -> int:
    known = dict(json.loads(st9.DESIGN.read_text()), fours=json.loads(FOUND.read_text()), ram_map=json.loads(RAM_MAP.read_text()))
    p = plan(KIND, None, known, json.loads(s2_2_shares.CENSUS.read_text()), json.loads(st9.CANDIDATES.read_text()))
    print(f"the run of the fours: {len(p['states'])} states, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state "
          f"({p['reads'][0][0]:#010x} .. {p['reads'][-1][0] + p['reads'][-1][1] - 1:#010x}), may write {p['may_write']:#010x}, "
          f"result {p['result_words']} words ({4 * p['result_words']} bytes)")
    for k, (s, said) in enumerate(zip(p["states"], p["predicted"])):
        frames = ", ".join(f"{far[-3:]} {'RAISED' if v['raised'] else 'quiet'} ({v['why']})" for far, v in said["frames"].items() if v["places_other_than_zero"])
        print(f"  {k:2d}  {s['name']:<58} cells {s['cells'] if len(s['cells']) <= 8 else str(len(s['cells'])) + ' of them'}\n"
              f"      bit 5 after the reads: {['shows' if x else 'no' for x in said['reads']]}   {frames}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
