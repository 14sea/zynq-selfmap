#!/usr/bin/env python3
"""S5.6: the graph, read from what the runs stored — docs/s5_plan.md, sections 21 and 22.

    s5_6_find.py [--part-1 DIR] [--part-2 DIR]     print the graph the stored runs give, as JSON; writes nothing

**What it is given**: the tables of the runs' verdicts, each judged again from its raw words by the chain
(host/s5_6_chain.py) — for each member, the 64 outputs as read with each bit of the address register turned alone
(part 1), and with each LUT turned over at address 0 (part 2). **It is not given what hangs on what in the design,
and does not read the file that has it.**

**How it reads.** In member p<j> a LUT gives what stands at its input j. From the base — every input and every output
zero — a *source* is turned: a bit of the register, or the output of a LUT. The LUTs that then read one are those
whose input j the source reaches: at once, or through the input j of LUTs between.

For input j of LUT y, take every source whose turning turned y in member p<j>. An input has one driver, so these lie
in a row: the driver; what drives the driver's input j; and so on up to a bit of the register. Each of the row turns
everything the one before it turns, and that one itself. **The driver is the one of the row that turns least.** The
program asks for exactly that — the sets one within another, each holding the source before it — and takes nothing
else for a driver:

  * no source turned the LUT: the input is listed, "no source turns it";
  * the sets do not lie one within another: listed, with the sources;
  * a bit of the register turned from all ones does not turn the LUTs it turns from zero: the inputs of that number
    of the LUTs in which the two differ are listed;
  * a LUT whose turn the design did not read, or that was not turned: every input that LUT could drive is unknown,
    and the graph is said not to be whole.

An input that is listed is in no graph.

**What the graph must give back.** From the graph alone every reading can be made again: which LUTs turn with which
source in which member. The program does that and counts the readings that come out otherwise. With no input listed
there must be none; and every pair of a source and a LUT with no way between them is a control that read nothing."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s5_6_states as st  # noqa: E402

SCHEMA, VERSION = "s5_6_graph", 1


def luts_of(outputs: int) -> frozenset[int]:
    return frozenset(y for y in range(st.LUTS) if outputs >> y & 1)


def name_of(source: tuple) -> dict:
    return {source[0]: source[1]}


def turned_by(as_loaded: list[dict], turned: list[dict]) -> tuple[dict, dict, list[int]]:
    """Of one member, from its tables: source -> the LUTs that read one with it turned, from the base of zero; the same
    for the bits of the register from the base of all ones (the LUTs that read zero); and the LUTs that were not turned
    or whose turn did not follow. A source is ("register", i) or ("lut", x); a LUT is not in its own set."""
    from_zero: dict[tuple, frozenset] = {}
    from_ones: dict[tuple, frozenset] = {}
    for row in as_loaded:
        if row.get("outputs") is None:
            continue
        value = int(row["outputs"], 16)
        if row["from"] == "zero":
            from_zero[("register", row["register_bit"])] = luts_of(value)
        else:
            from_ones[("register", row["register_bit"])] = luts_of(~value & (1 << st.LUTS) - 1)
    for row in turned:
        if row.get("follows") and row.get("outputs_turned_over") is not None:
            from_zero[("lut", row["lut"])] = luts_of(int(row["outputs_turned_over"], 16)) - {row["lut"]}
    return from_zero, from_ones, [x for x in range(st.LUTS) if ("lut", x) not in from_zero]


def row_of(y: int, sets: dict) -> tuple[list[tuple], str | None]:
    """The sources that turn LUT y, the one that turns least first; and why they are no row, or None."""
    mine = sorted((s for s in sets if y in sets[s]), key=lambda s: (len(sets[s]), s))
    if not mine:
        return mine, "no source turns it"
    for near, far in zip(mine, mine[1:]):
        if near[0] != "lut" or near[1] not in sets[far] or not sets[near] <= sets[far]:
            return mine, "the sets of the sources that turn it do not lie one within another"
    return mine, None


def reaches(pins: list[list[dict | None]], j: int) -> dict[tuple, frozenset]:
    """From a graph alone: source -> the LUTs it turns in member p<j> — those whose input j hangs on it, and those
    whose input j hangs on one of those."""
    on: dict[tuple, set] = {}
    for y in range(st.LUTS):
        p = pins[y][j]
        if p is not None:
            on.setdefault(("lut", p["lut"]) if "lut" in p else ("register", p["register"]), set()).add(y)
    out: dict[tuple, frozenset] = {}

    def below(source: tuple, seen: frozenset = frozenset()) -> frozenset:
        if source not in out:
            if source in seen:
                raise ValueError("the graph goes round")
            got = set(on.get(source, ()))
            for y in on.get(source, ()):
                got |= below(("lut", y), seen | {source})
            out[source] = frozenset(got)
        return out[source]

    for source in [("register", i) for i in range(st.INPUTS)] + [("lut", x) for x in range(st.LUTS)]:
        below(source)
    return out


def graph(as_loaded: dict[str, list[dict]], turned: dict[str, list[dict]], design: str | None = None) -> dict:
    """The graph from the tables: `as_loaded` member -> the lines of part 1's table; `turned` member -> the lines of
    part 2's tables of that member, of all its runs."""
    pins: list[list[dict | None]] = [[None] * st.INPUTS for _ in range(st.LUTS)]
    rows: list[list[list[dict]]] = [[[] for _ in range(st.INPUTS)] for _ in range(st.LUTS)]
    listed: list[dict] = []
    not_turned: dict[str, list[int]] = {}
    sets_of: dict[int, dict] = {}
    for j, member in enumerate(st.MEMBERS):
        from_zero, from_ones, missing = turned_by(as_loaded.get(member, []), turned.get(member, []))
        sets_of[j] = from_zero
        if missing:
            not_turned[member] = missing
        differ: set[int] = set()
        for i in range(st.INPUTS):
            a, b = from_zero.get(("register", i)), from_ones.get(("register", i))
            if a is None or b is None:
                differ |= set(range(st.LUTS))
            else:
                differ |= a ^ b
        for y in range(st.LUTS):
            mine, why = row_of(y, from_zero)
            if why is None and y in differ:
                why = "a bit of the register turned from all ones does not turn it as from zero"
            rows[y][j] = [name_of(s) for s in mine]
            if why is None:
                pins[y][j] = name_of(mine[0])
            else:
                listed.append({"lut": y, "input": j, "why": why, "sources": [name_of(s) for s in mine]})
    back = {"readings": 0, "turned": 0, "not_given_back": []}
    for j in range(st.INPUTS):
        try:
            made = reaches(pins, j)
        except ValueError:
            back["not_given_back"].append({"member": st.MEMBERS[j], "why": "the graph goes round"})
            continue
        for source, read in sorted(sets_of[j].items()):
            back["readings"] += st.LUTS - (source[0] == "lut")
            back["turned"] += len(read)
            if made[source] != read:
                back["not_given_back"].append({"member": st.MEMBERS[j], "source": name_of(source), "read": sorted(read), "by_the_graph": sorted(made[source])})
    with_driver = [p for six in pins for p in six if p is not None]
    return {"schema": SCHEMA, "schema_version": VERSION, "label": "half-open", "design": design,
            "what": "for each of the six inputs of each of the 64 probe LUTs, what it hangs on: the output of another of the LUTs, or a bit of the address register — "
                    "read from the device by turning each LUT over at address 0 with a write through the configuration port, and each bit of the register through the "
                    "register, under six contents of the LUTs in each of which a LUT gives what stands at one of its inputs",
            "not_said": "anything the design did not put there; a load that is no probe LUT; the second output of a LUT; an input at any state but the base, at which every "
                        "other input is zero",
            "whole": not not_turned and all(len(sets_of[j]) == st.INPUTS + st.LUTS for j in sets_of),
            "counts": {"inputs": st.LUTS * st.INPUTS, "with_a_driver": len(with_driver), "on_a_lut": sum(1 for p in with_driver if "lut" in p),
                       "on_the_register": sum(1 for p in with_driver if "register" in p), "listed": len(listed)},
            "pins": pins, "listed": listed, "not_turned": not_turned, "seen_through": rows, "given_back": back}


def edges(pins: list[list[dict | None]]) -> list[tuple[int, int, int]]:
    """(the LUT that drives, the LUT driven, the input) for every input a graph has on a LUT."""
    return sorted((p["lut"], y, j) for y, six in enumerate(pins) for j, p in enumerate(six) if p is not None and "lut" in p)


def main(argv: list[str] | None = None) -> int:
    import s5_6_chain
    ap = argparse.ArgumentParser()
    ap.add_argument("--part-1", type=Path, default=s5_6_chain.DIRS[1])
    ap.add_argument("--part-2", type=Path, default=s5_6_chain.DIRS[2])
    a = ap.parse_args(argv)
    try:
        found = s5_6_chain.found(a.part_1, a.part_2)
    except (OSError, ValueError) as e:
        print(f"REFUSED: {e}"); return 2
    print(json.dumps(found, indent=1))
    return 0 if found["whole"] and not found["listed"] and not found["given_back"]["not_given_back"] else 1


if __name__ == "__main__":
    sys.exit(main())
