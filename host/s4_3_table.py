#!/usr/bin/env python3
"""S4.3: what a part found, written out — docs/s4_plan.md, sections 31 and 32.

Two things, each from the verdicts the judge of S4.3 wrote (host/s4_3_judge.py) and from nothing else.

  * `close`: the tables of a part's runs closed into one. A run's table has a line for each cell of the run: its
    place, the bit as the readings of its two writes have it, what the design read at its address before, between and
    after, and whether all of that is as the rule says — the cell *follows*. Here it is asked whether the runs
    together are the part: **every cell S2.3's map has is in exactly one run's table, at the place the map has for
    it, and follows.**
  * `write_map`: the description written out (schemas/write_map_v1.schema.json), closed-book: an entry for each cell
    with its place, what was read of it, and the records it rests on; each held, entry for entry, to S2.3's map.

What an entry says: the bit at that place, turned over by a write through the configuration port, turned over the
cell the design reads at that address of that memory, and turned back by a second write, turned it back. It does not
say that the bit is entry n of a LUT's truth table, nor which input of a LUT a bit of the address goes to: nothing
here measures that, and the copied schema (schemas/self_map_v2.schema.json), whose one relation says it, is not used
(section 31, "What is written at the end")."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s4_1_states as st  # noqa: E402

BEFORE = {st.UP: "as the bitstream loaded it: every cell zero, and no write by user logic in the run",
          st.DOWN: "every cell set to one through the design before anything was read"}
STATES = ("follows", "does_not_follow")


def place_of(entry: dict) -> tuple:
    return (entry.get("address"), entry.get("cell"), entry.get("memory"), entry.get("ram_address"), entry.get("inverted"))


def close(runs: list[dict], ram_map: dict) -> dict:
    """The tables of a part's runs closed into one, or the reasons why they are not the part. `runs`: for each stored
    run its directory's name, its number, and the table its verdict has ("dir", "run", "table")."""
    out: dict = {"problems": [], "cells": len(ram_map["entries"]), "rows": {}}
    bad = out["problems"].append
    in_the_map = {e["cell"]: e for e in ram_map["entries"]}
    if len(in_the_map) != len(ram_map["entries"]):
        bad("S2.3's map has a cell twice")
    twice: list[int] = []
    for r in runs:
        for row in r["table"]:
            if row["cell"] in out["rows"]:
                twice.append(row["cell"])
            out["rows"][row["cell"]] = dict(row, run=r["run"], dir=r["dir"])
    missing = sorted(n for n in in_the_map if n not in out["rows"])
    other = sorted(n for n in out["rows"] if n not in in_the_map)
    moved = sorted(n for n, row in out["rows"].items() if n in in_the_map and place_of(row) != place_of(in_the_map[n]))
    not_following = sorted(n for n, row in out["rows"].items() if not row["follows"])
    out.update(in_a_table=len(out["rows"]), follow=sum(1 for row in out["rows"].values() if row["follows"]), cells_in_two_tables=sorted(set(twice)),
               cells_of_the_map_in_no_table=missing, cells_in_a_table_the_map_does_not_have=other, cells_not_at_the_place_the_map_has=moved,
               cells_that_do_not_follow=not_following)
    if twice:
        bad(f"{len(set(twice))} cell(s) are in the tables of two runs")
    if missing:
        bad(f"{len(missing)} cell(s) of S2.3's map are in no run's table")
    if other:
        bad(f"{len(other)} cell(s) in a run's table are not in S2.3's map")
    if moved:
        bad(f"{len(moved)} cell(s) are not at the place, or not the cell, S2.3's map has for them")
    if not_following:
        bad(f"{len(not_following)} cell(s) do not follow")
    out["outcome"] = ("1: every cell of S2.3's map, written through the configuration port, set and cleared the cell the design reads" if not out["problems"]
                      else "not the part: " + "; ".join(out["problems"]))
    return out


def write_map(design: dict, kind: str, runs: list[dict], ram_map: dict, closing: dict, map_name: str) -> dict:
    """The description of a part. `runs`: as for `close`, each with "result_sha256", "address" and "word" as well;
    `closing`: what `close` said of them; `map_name`: where S2.3's map is stored."""
    in_the_map = {e["cell"]: e for e in ram_map["entries"]}
    entries = []
    for n in sorted(closing["rows"]):
        row = closing["rows"][n]
        entries.append({"address": row["address"], "cell": n, "memory": row["memory"], "ram_address": row["ram_address"], "inverted": row["inverted"],
                        "state": STATES[0] if row["follows"] else STATES[1],
                        "bit": row["bit"], "the_design_read": row["the_design_read"],
                        "evidence": {"run": row["dir"], "writes": row["writes"], "records": row["records"]},
                        "in_the_map_of_s2_3": {"address": in_the_map[n]["address"], "confidence": in_the_map[n].get("confidence")} if n in in_the_map else None})
    return {"schema": "write_map", "schema_version": 1, "label": "closed-book",
            "what": "which bit of configuration memory, written through the configuration port, sets and clears which cell of the probe design's "
                    "LUT RAM as the design reads it (docs/s4_plan.md, section 31). For every cell: one write of the frame with that one bit turned "
                    "over, the design read at every address, a second write that turns the bit back, the design read again. An address is the "
                    "frame address the device named, a word of the frame read there (0 the first) and a bit of that word (0 the least significant).",
            "design": design["name"], "part": kind, "the_ram_before": BEFORE[kind],
            "numbering": "cell = 64 x memory + ram_address. memory: which bit of the design's data register reads it (0 to 3). ram_address: what "
                         "the design's address register held (0 to 63).",
            "not_said": "that a bit is entry n of a LUT's truth table, or which input of a LUT a bit of the address goes to; whether the second "
                        "frame of a write is written; anything of a frame no run read",
            "cells": closing["cells"], "held_to": map_name,
            "counts": {STATES[0]: sum(1 for e in entries if e["state"] == STATES[0]), STATES[1]: sum(1 for e in entries if e["state"] == STATES[1])},
            "runs": [{"dir": r["dir"], "run": r["run"], "address": r["address"], "word": r["word"], "cells": len(r["table"]), "result_sha256": r["result_sha256"]}
                     for r in runs],
            "entries": entries}
