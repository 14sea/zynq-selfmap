#!/usr/bin/env python3
"""S4.4e, round 2: what a part found, with what round 1 found of it, written out — docs/s4_plan.md, sections 63, 64 and 69.

Round 1's description of a part (host/s4_4e_table.py, schemas/srl_write_map_v1.schema.json) has an entry for every
place of S2.4's map and says of 140 of them that they were not written. Round 2 writes those. Here its tables are
closed over the same map **together with round 1's description of the same part**, and the description of the two
rounds is written (schemas/srl_write_map_v2.schema.json): every place of the map, each with the round and the run
that wrote it.

  * `close`: every place is given one of round 1's four states. A place in a table of round 2 has its state from
    that table; a place round 1 wrote has the state round 1's description gives it; any other is `not_written`.
    And it is asked whether the runs are the round — as round 1's closing asks — and whether round 1's description
    is of this map, this design and this part, and has written exactly the places round 1's rule takes.
  * `write_map`: the description of the two rounds.

**What `as_said` says depends on the kind of place**, and the description says the kind of each:

  * `alone` (round 1) — the bit, turned over by a write through the configuration port, turned over the output of
    the shift register the map has for it, as the design reads it, and no other of the 128; a second write turned
    it back;
  * `beside` (round 2) — the same, of a place with another place of its cell in the two frames the write reads
    back: and those other places read turned with it after the first write, and as stored after the second;
  * `inverted` (round 2) — **the write did not stay**: read back straight after each of the two writes, the two
    frames are what they were before it in every bit, and the design read every output at the part's value
    throughout.

So beside the state each written entry says two things plainly, from its readings and from nothing said
beforehand: whether the place kept the first write, and whether the design read its output otherwise after it.

It does not say what a place is to the register, nor why a place of one kind keeps a write and one of another
does not."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s4_4c_states as stc  # noqa: E402
import s4_judge  # noqa: E402
import s4_4e2_states as st2  # noqa: E402
import s4_4e_states as ste  # noqa: E402
from s4_4e_table import AS_SAID, BEFORE, NO_RUN, NOT_AS_SAID, NOT_ASKED, NOT_WRITTEN, STATES, name_of  # noqa: E402,F401

ALONE, BESIDE, INVERTED = "alone", "beside", "inverted"
KINDS = (ALONE, BESIDE, INVERTED)
KIND_OF = {st2.LEFT_OUT: BESIDE, st2.INVERTED: INVERTED}
SAID = {ALONE: "while the place is turned over the design reads that output otherwise than the part's value and no other of the 128; after the second write "
               "every output reads the part's value; the two frames read back after the first write are the stored ones but for the place, and after the "
               "second the stored ones",
        BESIDE: "as of a place that is alone — and the two frames read back after the first write are the stored ones but for the place and the other "
                "places of its cell that lie in them, which the write names: at both writes what was read back is other than what was sent in those "
                "named bits and in no other",
        INVERTED: "the write does not stay: at both writes what is read back straight after is what was read straight before, in every bit of the two "
                  "frames — other than what was sent in the place and nowhere else; the design reads every output at the part's value throughout; the "
                  "two frames read back are the stored ones after each write"}


def kinds(census: dict, srl_map: dict) -> dict[str, tuple[str, int, int]]:
    """Of every place the two rounds write: its kind, the round and the run that writes it."""
    out = {name_of(p): (ALONE, 1, r["run"]) for r in ste.runs(census, srl_map) for p in r["places"]}
    for r in st2.runs(census, srl_map):
        for p in r["places"]:
            out[name_of(p)] = (KIND_OF[r["kind"]], st2.ROUND, r["run"])
    return out


def round_1_wanting(before, part: str, design_name: str, map_name: str, in_the_map: dict, of: dict) -> list[str]:
    """Why round 1's description is not one this closing can stand on: [] if it is of this part, this design and
    this map, has an entry for each place of the map with the cell and the kind of place the map has, and has
    written exactly the places round 1's rule takes."""
    if not isinstance(before, dict) or (before.get("schema"), before.get("schema_version"), before.get("round")) != ("srl_write_map", 1, 1):
        return ["there is no description of round 1"]
    why = []
    if (before.get("part"), before.get("design"), before.get("held_to")) != (part, design_name, map_name):
        why.append("round 1's description is not of this part, this design and this stored map")
    entries = before.get("entries")
    if not isinstance(entries, list) or any(not isinstance(e, dict) for e in entries):
        return why + ["round 1's description has no entries"]
    by = {e.get("address"): e for e in entries}
    if len(by) != len(entries) or set(by) != set(in_the_map):
        return why + ["round 1's description has not one entry for each place of the map"]
    if any((e.get("cell"), e.get("inverted")) != (in_the_map[a]["cell"], in_the_map[a]["inverted"]) for a, e in by.items()):
        why.append("round 1's description has a place at another cell, or of another kind, than the map")
    if any(e.get("state") not in STATES for e in entries):
        why.append("round 1's description has an entry in no state")
    elif {a for a, e in by.items() if e["state"] != NOT_WRITTEN} != {a for a, (_, rnd, _) in of.items() if rnd == 1}:
        why.append("round 1's description has not written exactly the places round 1's rule takes")
    return why


def stands(before, part: str, design_name: str, map_name: str, census: dict, srl_map: dict) -> list[str]:
    """`round_1_wanting`, from the map and the census: asked by the chain before any run of round 2 is made."""
    in_the_map = {name_of(p): p for places in stc.places_of(srl_map).values() for p in places}
    return round_1_wanting(before, part, design_name, map_name, in_the_map, kinds(census, srl_map))


def close(runs: list[dict], census: dict, srl_map: dict, before, part: str, design_name: str, map_name: str) -> dict:
    """The tables of round 2's runs of a part closed over the map with round 1's description of it, or the reasons why
    they are not the two rounds. `runs`: for each stored run its directory's name, its number, and the table its
    verdict has; `before`: round 1's description of the part, as it is stored."""
    out: dict = {"problems": [], "rows": {}}
    bad = out["problems"].append
    by_cell = stc.places_of(srl_map)
    in_the_map = {name_of(p): p for places in by_cell.values() for p in places}
    of = kinds(census, srl_map)
    taken = {a: run for a, (_, rnd, run) in of.items() if rnd == st2.ROUND}
    twice: list[str] = []
    for r in runs:
        for row in r["table"]:
            if row["address"] in out["rows"]:
                twice.append(row["address"])
            out["rows"][row["address"]] = dict(row, run=r["run"], dir=r["dir"])
    other = sorted(a for a in out["rows"] if a not in in_the_map)
    moved = sorted(a for a, row in out["rows"].items() if a in in_the_map and (row["cell"], row["inverted"]) != (in_the_map[a]["cell"], in_the_map[a]["inverted"]))
    not_the_rules = sorted(a for a, row in out["rows"].items() if a in in_the_map and taken.get(a) != row["run"])
    wanting = round_1_wanting(before, part, design_name, map_name, in_the_map, of)
    first = {} if wanting else {e["address"]: e for e in before["entries"]}
    states: dict[str, dict] = {}
    for a in in_the_map:
        row = out["rows"].get(a)
        if row is not None:
            states[a] = {"state": AS_SAID if row["as_said"] else NOT_AS_SAID if row["asked"] else NOT_ASKED, "round": st2.ROUND}
        elif a in first and first[a]["state"] != NOT_WRITTEN:
            states[a] = {"state": first[a]["state"], "round": 1}
        else:
            states[a] = {"state": NOT_WRITTEN, "round": None, "why": NO_RUN}
    missing = sorted(a for a in taken if a not in out["rows"])
    out.update(places=len(in_the_map), states=states, in_a_table=len(out["rows"]), from_round_1=sum(1 for x in states.values() if x["round"] == 1),
               counts={s: sum(1 for x in states.values() if x["state"] == s) for s in STATES},
               counts_by_kind={k: {s: sum(1 for a, x in states.items() if x["state"] == s and of.get(a, (None,))[0] == k) for s in STATES} for k in KINDS},
               places_in_two_tables=sorted(set(twice)), places_the_rule_takes_in_no_table=missing, places_in_a_table_the_map_does_not_have=other,
               places_not_the_cell_the_map_has=moved, places_in_a_table_of_another_run_than_the_rule_s=not_the_rules, round_1_wanting=wanting)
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
    for w in wanting:
        bad(w)
    n, k = out["counts"], out["counts_by_kind"]
    out["outcome"] = ("not the two rounds: " + "; ".join(out["problems"]) if out["problems"] else
                      f"of the {len(in_the_map)} places of S2.4's map {len(out['rows'])} are in a table of round 2 and {out['from_round_1']} were written in "
                      f"round 1; {n[NOT_WRITTEN]} are written in neither. As said beforehand, of their kind: {k[ALONE][AS_SAID]} alone — the design read that "
                      f"output turned and no other, and a second write turned it back; {k[BESIDE][AS_SAID]} beside another place of their cell — the same, the "
                      f"other place turned with them; {k[INVERTED][AS_SAID]} inverted — the write did not stay and the design read nothing otherwise. "
                      f"Not as said: {n[NOT_AS_SAID]}; not asked, their run not having come to both their writes: {n[NOT_ASKED]}")
    return out


def facts(bit: dict, otherwise: dict, register: int, output: int) -> dict:
    """Two things of a written place, from its readings: whether it kept the first write — the bit, read before the
    second write, other than before the first — and whether the design read its output otherwise than the part's
    value in every set of readings between the two writes. None where the run did not come to say.

    A set is listed in a run's table by output and then by register, and no more than the judge's BITS_LISTED of
    it: a list that long which ends before the place's output says nothing of it, and the answer is then None unless
    another set says no."""
    was, then = bit["before_the_first_write"], bit["before_the_second_write"][1]
    sets = otherwise["turned_over"]

    def in_the(s: list[dict]) -> bool | None:
        if any((o["register"], o["output"]) == (register, output) for o in s):
            return True
        return None if len(s) >= s4_judge.BITS_LISTED and (s[-1]["output"], s[-1]["register"]) < (output, register) else False
    each = [in_the(s) for s in sets]
    return {"kept_the_first_write": None if was is None or then is None else was != then,
            "the_design_read_its_output_otherwise": None if not sets else False if False in each else None if None in each else True}


def write_map(design: dict, part: str, runs: list[dict], srl_map: dict, closing: dict, map_name: str, before: dict, round_1: dict, census: dict) -> dict:
    """The description of the two rounds of a part. `runs`: as for `close`, each with "result_sha256", "address" and
    "word" as well; `closing`: what `close` said of them; `before`: round 1's description; `round_1`: where it is
    stored and the checksum of that file ("dir", "srl_write_map_sha256")."""
    by_cell = stc.places_of(srl_map)
    of = kinds(census, srl_map)
    first = {e["address"]: e for e in before["entries"]}
    entries = []
    for p in sorted((p for places in by_cell.values() for p in places), key=lambda p: (p["address"], p["word"], p["bit"])):
        a = name_of(p)
        row, state = closing["rows"].get(a), closing["states"][a]
        e = {"address": a, "cell": p["cell"], "register": p["register"], "output": p["output"], "inverted": p["inverted"], "kind": of[a][0] if a in of else None,
             "round": state["round"], "state": state["state"]}
        if row is not None:
            e.update(bit=row["bit"], the_design_read_otherwise=row["the_design_read_otherwise"], **facts(row["bit"], row["the_design_read_otherwise"], p["register"], p["output"]),
                     names=row["names"], reading_c=row["reading_c"], not_as_said=row["not_as_said"],
                     evidence={"round": st2.ROUND, "run": row["dir"], "writes": row["writes"], "records": row["records"]})
        elif state["round"] == 1:
            was = first[a]
            e.update(bit=was["bit"], the_design_read_otherwise=was["the_design_read_otherwise"], **facts(was["bit"], was["the_design_read_otherwise"], p["register"], p["output"]),
                     not_as_said=was["not_as_said"], evidence=dict(was["evidence"], round=1))
        else:
            e["why_not_written"] = state["why"]
        entries.append(e)
    return {"schema": "srl_write_map", "schema_version": 2, "label": "closed-book",
            "what": "which bit of configuration memory, written through the configuration port, sets which output of the probe design's shift registers as "
                    "the design reads it — and which does not keep a write (docs/s4_plan.md, sections 63 and 69). For every place whose state is as_said or "
                    "not_as_said: one write of the frame with that one bit turned over, the design read at all 32 addresses, a second write of the same "
                    "frame with that bit turned over from what it then read, the design read again. A place whose state is not_asked is in a run that did "
                    "not come to both its writes. An address is the frame address the device named, a word of the frame read there (0 the first) and a "
                    "bit of that word (0 the least significant).",
            "design": design["name"], "round": st2.ROUND, "part": part, "the_registers_before": BEFORE[part],
            "numbering": "cell = 32 x register + output. register: which bit of the design's data register reads it (0 to 3). output: what the design's "
                         "address register chooses (0 to 31).",
            "kinds": {ALONE: "reads its output as it is; no other place of its cell lies in the frame written or in the frame after it (round 1)",
                      BESIDE: "reads its output as it is; another place of its cell lies in the frame written or in the frame after it (round 2)",
                      INVERTED: "reads its output inverted (round 2)"},
            "said_beforehand": SAID,
            "not_said": "what a place is to the register; why a place of one kind keeps a write and a place of another does not; anything of a place "
                        "that was not written; anything of a frame no run read",
            "places": closing["places"], "held_to": map_name, "counts": closing["counts"], "counts_by_kind": closing["counts_by_kind"],
            "round_1": {"dir": round_1["dir"], "srl_write_map_sha256": round_1["srl_write_map_sha256"], "runs": before["runs"]},
            "runs": [{"dir": r["dir"], "run": r["run"], "address": r["address"], "word": r["word"], "places": len(r["table"]), "result_sha256": r["result_sha256"]}
                     for r in runs],
            "entries": entries}
