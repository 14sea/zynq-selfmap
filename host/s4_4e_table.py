#!/usr/bin/env python3
"""S4.4e: what a part found, written out — docs/s4_plan.md, sections 63 and 64.

Two things, each from the verdicts the judge of S4.4e wrote (host/s4_4e_judge.py), from S2.4's map and from nothing
else.

  * `close`: the tables of a part's runs closed into one. A run's table has a line for each place the run wrote: the
    bit as the readings of its two writes have it, which outputs the design read otherwise than the part's value
    while it was turned over and after it was turned back, and whether all of that is as section 63 says beforehand.
    Here every place S2.4's map has is given one of four states: `as_said`; `not_as_said`; `not_asked` — in a run's
    table, and the run did not come to both its writes; `not_written` — in no table, with the reason. And it is
    asked whether the runs together are the round: no place in two tables, every line at a place the map has, and
    every place the round's rule takes in a table.
  * `write_map`: the description written out (schemas/srl_write_map_v1.schema.json), closed-book: an entry for each
    place of the map.

What an entry in the state `as_said` says: the bit at that place, turned over by a write through the configuration
port, turned over the output of the shift register the map has for it, as the design reads it, and no other of the
128; and turned back by a second write, turned it back. It does not say what a place is to the register, nor
anything of a place that was not written."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s4_4c_states as stc  # noqa: E402
import s4_4e_states as ste  # noqa: E402

BEFORE = {ste.ZERO: "32 zeros shifted into all four registers through the design before anything was read: every output zero",
          ste.ONE: "32 ones shifted into all four registers through the design before anything was read: every output one"}
AS_SAID, NOT_AS_SAID, NOT_ASKED, NOT_WRITTEN = "as_said", "not_as_said", "not_asked", "not_written"
STATES = (AS_SAID, NOT_AS_SAID, NOT_ASKED, NOT_WRITTEN)
INVERTED = "it reads its output inverted: left to round 2 (docs/s4_plan.md, section 63)"
BESIDE = "another place of its cell lies in the frame written or in the frame after it: left to round 2 (docs/s4_plan.md, section 63)"
NO_RUN = "the run that writes it is not among these"


def name_of(p: dict) -> str:
    return f"{p['address']:#010x}/{p['word']}/{p['bit']}"


def close(runs: list[dict], census: dict, srl_map: dict) -> dict:
    """The tables of a part's runs closed into one, or the reasons why they are not the round. `runs`: for each stored
    run its directory's name, its number, and the table its verdict has ("dir", "run", "table")."""
    out: dict = {"problems": [], "rows": {}}
    bad = out["problems"].append
    by_cell = stc.places_of(srl_map)
    in_the_map = {name_of(p): p for places in by_cell.values() for p in places}
    taken = {name_of(p): r["run"] for r in ste.runs(census, srl_map) for p in r["places"]}        # every place the round's rule takes, and in which run
    left = {name_of(p) for r in ste.runs(census, srl_map) for p in r["left_out"]}
    twice: list[str] = []
    for r in runs:
        for row in r["table"]:
            if row["address"] in out["rows"]:
                twice.append(row["address"])
            out["rows"][row["address"]] = dict(row, run=r["run"], dir=r["dir"])
    other = sorted(a for a in out["rows"] if a not in in_the_map)
    moved = sorted(a for a, row in out["rows"].items() if a in in_the_map and (row["cell"], row["inverted"]) != (in_the_map[a]["cell"], in_the_map[a]["inverted"]))
    not_the_rules = sorted(a for a, row in out["rows"].items() if a in in_the_map and taken.get(a) != row["run"])
    states: dict[str, dict] = {}
    for a, p in in_the_map.items():
        row = out["rows"].get(a)
        if row is not None:
            states[a] = {"state": AS_SAID if row["as_said"] else NOT_AS_SAID if row["asked"] else NOT_ASKED}
        else:
            states[a] = {"state": NOT_WRITTEN, "why": INVERTED if p["inverted"] else BESIDE if a in left else NO_RUN}
    missing = sorted(a for a in taken if a not in out["rows"])
    out.update(places=len(in_the_map), states=states, in_a_table=len(out["rows"]),
               counts={s: sum(1 for x in states.values() if x["state"] == s) for s in STATES},
               places_in_two_tables=sorted(set(twice)), places_the_rule_takes_in_no_table=missing, places_in_a_table_the_map_does_not_have=other,
               places_not_the_cell_the_map_has=moved, places_in_a_table_of_another_run_than_the_rule_s=not_the_rules)
    if twice:
        bad(f"{len(set(twice))} place(s) are in the tables of two runs")
    if missing:
        bad(f"{len(missing)} place(s) the round's rule takes are in no run's table")
    if other:
        bad(f"{len(other)} place(s) in a run's table are not in S2.4's map")
    if moved:
        bad(f"{len(moved)} place(s) are not the cell, or not the kind of place, S2.4's map has for them")
    if not_the_rules:
        bad(f"{len(not_the_rules)} place(s) are in the table of a run the round's rule does not give them")
    n = out["counts"]
    out["outcome"] = ("not the round: " + "; ".join(out["problems"]) if out["problems"] else
                      f"of the {len(in_the_map)} places of S2.4's map {len(out['rows'])} are in a run's table: {n[AS_SAID]} written, written back and as said "
                      f"beforehand — the design read that output turned and no other, and a second write turned it back — {n[NOT_AS_SAID]} written, written "
                      f"back and not as said, {n[NOT_ASKED]} not asked, their run not having come to both their writes; {n[NOT_WRITTEN]} are in no run of this round")
    return out


def write_map(design: dict, part: str, runs: list[dict], srl_map: dict, closing: dict, map_name: str) -> dict:
    """The description of a part. `runs`: as for `close`, each with "result_sha256", "address" and "word" as well;
    `closing`: what `close` said of them; `map_name`: where S2.4's map is stored."""
    by_cell = stc.places_of(srl_map)
    entries = []
    for p in sorted((p for places in by_cell.values() for p in places), key=lambda p: (p["address"], p["word"], p["bit"])):
        a = name_of(p)
        row, state = closing["rows"].get(a), closing["states"][a]
        e = {"address": a, "cell": p["cell"], "register": p["register"], "output": p["output"], "inverted": p["inverted"], "state": state["state"]}
        if row is None:
            e["why_not_written"] = state["why"]
        else:
            e.update(bit=row["bit"], the_design_read_otherwise=row["the_design_read_otherwise"], not_as_said=row["not_as_said"],
                     evidence={"run": row["dir"], "writes": row["writes"], "records": row["records"]})
        entries.append(e)
    return {"schema": "srl_write_map", "schema_version": 1, "label": "closed-book",
            "what": "which bit of configuration memory, written through the configuration port, sets which output of the probe design's shift registers as "
                    "the design reads it (docs/s4_plan.md, section 63). For every place whose state is as_said or not_as_said: one write of the frame with "
                    "that one bit turned over, the design read at all 32 addresses, a second write that turns the bit over again, the design read again. A "
                    "place whose state is not_asked is in a run that did not come to both its writes. An address is the frame address "
                    "the device named, a word of the frame read there (0 the first) and a bit of that word (0 the least significant).",
            "design": design["name"], "round": 1, "part": part, "the_registers_before": BEFORE[part],
            "numbering": "cell = 32 x register + output. register: which bit of the design's data register reads it (0 to 3). output: what the design's "
                         "address register chooses (0 to 31).",
            "said_beforehand": "while the place is turned over the design reads that output otherwise than the part's value and no other of the 128; after "
                               "the second write every output reads the part's value; the two frames read back after the first write are the stored ones but "
                               "for the place, and after the second the stored ones",
            "not_said": "what a place is to the register; anything of a place that was not written; whether the second frame of a write is written; "
                        "anything of a frame no run read",
            "places": closing["places"], "held_to": map_name, "counts": closing["counts"],
            "runs": [{"dir": r["dir"], "run": r["run"], "address": r["address"], "word": r["word"], "places": len(r["table"]), "result_sha256": r["result_sha256"]}
                     for r in runs],
            "entries": entries}
