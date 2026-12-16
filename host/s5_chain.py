#!/usr/bin/env python3
"""S5.1, S5.2 and S5.3 as three chains of runs — docs/s5_plan.md, sections 4, 5 and 11.

    s5_chain.py PART                 say where the chain of that part stands; touches no serial port, writes nothing
    s5_chain.py PART --go            go on with it on the board, run after run, until it is complete, held or halted
    s5_chain.py PART --go --max-new N          and add at most N runs

PART is 1, 2 or 3; `--dir DIR` names another directory than the part's own.

    1    evidence/s5_1_17A6    the members zero and one, all of block type 0: sixteen runs. Writes candidates.json
    2    evidence/s5_2_17A6    d0 to d14, then w1 to w15, over the frames with candidates: thirty runs. Writes table.json
    3    evidence/s5_3_17A6    w16, all of block type 0: eight runs. Writes confirmed.json

The state of a chain is its stored runs and nothing else. Each run is taken from its files and judged again from its
raw words, against the plan of that run, before it is relied on; what its record must show of the image, the bitstream
of its member and both lists is what the chain of S2.3 asks. What a part makes of its runs is worked out from the
frames in their results, with host/s5_decode.py.

**What stands between the runs.**

  * The first run of part 1 is made alone: no second before it is committed to git as it stands.
  * A run of part 2 is made only where part 1 is complete when its stored runs are taken again, its candidates.json is
    what they give, and the directory is committed; one of part 3 only where the same holds of part 2 and its
    table.json: **the table is in git before the member that confirms it is read**.
  * Every run must read CTL0 as the runs of S2.2 did.
  * **The sets are kept with the runs**: before a chain's first run the set of every member of the part is copied
    beside them, with the image. The runs are held to these from then on; they must be the sets the build writes in
    every word but the three that say which image it is.

**What halts a chain**, beside a run that is not as planned: in part 1, a column of the census that holds fewer
candidates than one LUT has cells — a thing to be looked at before more is read (section 5, outcome 3) — or no
candidate at all, or frames with candidates that do not fit one run's list; in part 2, a cell with no claimant or with
more than one; in part 3, a cell that does not read as the table says. Fewer candidates than cells halt nothing in
part 1: the outcome says so, and whether part 2 is made is the owner's word, as it is in any case.

Nothing is run again: a run directory that does not hold a passing run stays where it is until the owner has it set
aside. No database is read and nothing is graded; the prediction is not read here."""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s5_decode  # noqa: E402
import s5_judge  # noqa: E402
import s5_states as st  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, crc, declared, ready  # noqa: E402
from s2_3_chain import bound  # noqa: E402

DIRS = {1: st.CANDIDATES.parent, 2: ROOT / "evidence" / "s5_2_17A6", 3: ROOT / "evidence" / "s5_3_17A6"}
MEMBERS = {1: st.UNIFORM, 2: st.DIGIT + s5_decode.ASKED, 3: (st.CONFIRMS,)}
PRODUCT = {1: st.CANDIDATES.name, 2: "table.json", 3: "confirmed.json"}
IMAGE_WORDS = ("image_sha256", "image_crc32", "image_bytes")     # the only words in which a set kept with the runs may differ from the build's
LISTED = s5_decode.LISTED


def runs_of(part: int, known: dict) -> list[tuple[str, int | None]]:
    """The runs of a part in order: (member, share)."""
    every = range(len(st.shares(known["census"], known)))
    return [(m, s) for m in MEMBERS[part] for s in (every if st.kind_of(m) == st.WHOLE else (None,))]


def built_sets(part: int) -> dict[str, dict]:
    """The sets of the part's members as the build writes them."""
    return {m: json.loads(s1a_run.STAGES[st.set_of(m)]["expected"].read_text()) for m in MEMBERS[part]}


def kept_name(member: str) -> str:
    return f"expected_{st.set_of(member)}.json"


def sets(root: Path, built: dict[str, dict]) -> tuple[dict[str, dict], list[str]]:
    """The sets the runs under `root` are held to — the ones kept with them; the build's where none is kept — and why
    they cannot be had. All of a chain name one image."""
    out, problems = {}, []
    kept = [m for m in built if (root / kept_name(m)).exists() or (root / kept_name(m)).is_symlink()]
    if kept and len(kept) != len(built):
        problems.append(f"the sets of {len(kept)} of the part's {len(built)} members are kept with the runs, not of all")
    if not kept and (root / "run00").exists():
        problems.append("runs are stored and the sets they were made with are not kept beside them")
    for m, base in built.items():
        out[m] = base
        if m not in kept:
            continue
        try:
            theirs = json.loads((root / kept_name(m)).read_text())
        except (OSError, ValueError):
            problems.append(f"the set kept with the runs ({kept_name(m)}) is not a file that can be read"); continue
        if not isinstance(theirs, dict) or {k: v for k, v in theirs.items() if k not in IMAGE_WORDS} != {k: v for k, v in base.items() if k not in IMAGE_WORDS}:
            problems.append(f"the set kept with the runs ({kept_name(m)}) is not the set the build writes now, in more than which image it is"); continue
        out[m] = theirs
    if len({tuple(str(s.get(w)) for w in IMAGE_WORDS) for s in out.values()}) > 1:
        problems.append("the sets of the part do not name one image")
    return out, problems


def read_run(d: Path, member: str, share: int | None, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan of
    that run (`exp`: its set with the plan's lists). Everything found wanting is listed in "problems"; the frames of
    a run with none are under "_frames"."""
    stage = st.set_of(member)
    out: dict = {"dir": d.name, "member": member, "share": share, "problems": []}
    bad = out["problems"].append
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError):
        bad("there is no run record"); return out
    if not isinstance(rec, dict):
        bad("the run record is not a record"); return out
    if rec.get("stage") != stage:
        bad(f"the run record is of stage {rec.get('stage')}, not {stage}")
    plan = rec.get("plan") if isinstance(rec.get("plan"), dict) else {}
    if (plan.get("kind"), plan.get("share")) != (st.kind_of(member), share):
        bad(f"the run is {plan.get('kind')}, share {plan.get('share')}; the chain plans {member} {st.kind_of(member)}, share {share} for it")
    for p in bound(rec, d, exp, held):
        bad(p)
    if rec.get("restart"):
        bad(f"a reply showed an exception or a restart: {rec['restart']}")
    if not rec.get("went"):
        bad("the prober was not started")
    if rec.get("stop"):
        bad(f"the run script stopped: {rec['stop']}")
    if rec.get("verdict") != "PASS":
        bad(f"the run script's verdict is {rec.get('verdict')}: {rec.get('problems')}")
    if not rec.get("card_verified"):
        bad("the card copy was not verified")
    try:
        raw = (d / "result.bin").read_bytes()
    except OSError:
        bad("there is no stored result"); return out
    if len(raw) % 4 or crc(raw) != rec.get("board_crc32"):
        bad("the stored result is not the one whose checksum the board gave"); return out
    out["result_sha256"] = hashlib.sha256(raw).hexdigest()
    words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
    v = json.loads(json.dumps(s5_judge.judge(words, known, s1a_run.planned_words(exp))))
    out["judge"] = v["verdict"]
    if v["verdict"] != "PASS":
        bad(f"the judge says {v['verdict']}: {v['problems'][:3]}")
    try:
        stored = json.loads((d / "verdict.json").read_text())
    except (OSError, ValueError):
        stored = None
    if stored != v:
        bad("the verdict stored beside the result is not what the judge says of the stored result")
    run = v.get("run") or {}
    if v["verdict"] == "PASS" and (run.get("member"), run.get("share")) != (member, share):
        bad(f"the result is of {run.get('member')}, share {run.get('share')}: not the run the chain plans here")
    bit_5 = v.get("bit_5") or {}
    out.update(reads=exp["plan"]["reads"], frames=v.get("frames_read"), first=exp["plan"]["first"], last=exp["plan"]["last"],
               ctl0=(v.get("registers", {}).get("CTL0", {}) or {}).get("value"),
               bit_5_shown_after_records=bit_5.get("shown_after_records", []), bit_5_still_set_after_clearing=bit_5.get("still_set_after_clearing", []))
    if not out["problems"] and out["ctl0"] != known.get("ctl0_in_s2_2"):
        bad(f"CTL0 read {out['ctl0']} in this run and {known.get('ctl0_in_s2_2')} in the runs of S2.2, under which the census's shares were read")
    if not out["problems"]:
        out["_frames"] = s5_judge.frames(words)
    return out


def together(runs: list[dict]) -> dict[str, dict[int, list[int]]]:
    """The frames of each member, from all its runs."""
    out: dict[str, dict[int, list[int]]] = {}
    for r in runs:
        its = out.setdefault(r["member"], {})
        if set(its) & set(r["_frames"]):
            raise ValueError(f"two runs of {r['member']} read one frame")
        its.update(r["_frames"])
    return out


def written(place: tuple[int, int, int]) -> dict:
    return {"far": f"{place[0]:#010x}", "word": place[1], "bit": place[2]}


def close_1(frames: dict, known: dict) -> dict:
    """What zero and one together say: the candidates, by frame and by column of the census."""
    lay = s2_2_shares.layout(known["census"])
    problems: list[str] = []
    for m in st.UNIFORM:
        if set(frames[m]) != set(lay["block0"]):
            problems.append(f"under {m} {len(frames[m])} addresses were read; block type 0 has {len(lay['block0'])} in the census")
    if problems:
        return {"problems": problems}
    found = s5_decode.candidates(frames["zero"], frames["one"])
    by_frame: dict[int, int] = {}
    by_column: dict[tuple, int] = {}
    for far, _, _ in found:
        by_frame[far] = by_frame.get(far, 0) + 1
        by_column[lay["column"][far]] = by_column.get(lay["column"][far], 0) + 1
    few = {c: n for c, n in by_column.items() if n < st.DEPTH}
    n = len(found)
    outcome = ("no candidate" if not n else f"2: fewer candidates ({n}) than the design has cells ({st.CELLS})" if n < st.CELLS
               else f"1: as many candidates as the design has cells ({n}), or more: {n - st.CELLS} more")
    if not n:
        problems.append("nothing follows the content of the LUTs")
    if few:
        outcome += "; 3: and candidates where no LUT can lie whole"
        problems.append(f"{len(few)} column(s) of the census hold fewer candidates than one LUT has cells: "
                        + ", ".join(f"{c[1]} half, row {c[2]}, column {c[3]}: {k}" for c, k in sorted(few.items())[:LISTED]))
    where = {"frames_with_candidates": {f"{far:#010x}": k for far, k in sorted(by_frame.items())}}
    reads = st.candidate_reads(known["census"], where) if n else []
    if len(reads) > s2_2_shares.LIST_MAX:
        problems.append(f"the frames with candidates take {len(reads)} reads; one run's list holds {s2_2_shares.LIST_MAX}")
    return {"problems": problems, "outcome": outcome, "candidates": n, "candidates_inverted": sum(found.values()), "cells_in_the_design": st.CELLS,
            "reads_a_run_of_part_2": len(reads), **where,
            "columns": [{"half": c[1], "row": c[2], "column": c[3], "candidates": k} for c, k in sorted(by_column.items())], "_found": found}


def close_2(frames: dict, found: dict) -> dict:
    """What the digits and the words say of the candidates: the table, or which cells have none."""
    x = s5_decode.cells(found, frames)
    problems: list[str] = []
    if x["without"]:
        problems.append(f"{len(x['without'])} cell(s) have no place, the first {x['without'][:4]}")
    if x["several"]:
        problems.append(f"{len(x['several'])} cell(s) have more than one claimant after {s5_decode.ASKED[-1]}, the first {x['several'][0][0]}")
    other = s5_decode.others(found, frames)
    return {"problems": problems, "outcome": f"5: one place for each of the {st.CELLS} cells" if not problems else "6: not every cell has one place",
            "candidates": x["candidates"], "cells_claimed_after_the_digits": x["cells_claimed_after_the_digits"],
            "cells_by_claims_after_the_digits": {str(k): v for k, v in sorted(x["claims_a_cell_after_the_digits"].items())},
            "cells_with_one_place": len(x["table"]), "cells_inverted": sum(i for _, i in x["table"].values()),
            "false_claimants": len(x["false"]), "false_claimants_parted_by": {m: x["false_parted_by"][m] for m in s5_decode.ASKED if m in x["false_parted_by"]},
            "bits_that_move_and_are_no_candidates": len(other), "_cells": x}


def close_3(frames: dict, table: dict, known: dict) -> dict:
    whole = frames[st.CONFIRMS]
    lay = s2_2_shares.layout(known["census"])
    problems = [] if set(whole) == set(lay["block0"]) else [f"{len(whole)} addresses were read; block type 0 has {len(lay['block0'])} in the census"]
    c = s5_decode.confirmed(table, whole)
    if not c["holds"]:
        problems.append(f"{len(c['wrong'])} cell(s) do not read as the table says, {len(c['not_read'])} were not read: {(c['wrong'] + c['not_read'])[:LISTED]}")
    return {"problems": problems, "outcome": f"7: all {st.CELLS} cells read as the table says" if not problems else "a contradiction to the table", **c}


def assess(part: int, root: Path, built: dict[str, dict], known: dict, before: dict | None = None) -> dict:
    """Where the chain of a part stored under `root` stands: every run in order, each with the decision taken after it,
    and then "go on" (with the next run), "complete", "halted" (with the reasons), or "waits": nothing was run and
    the part before is not complete. `known`: what the run script
    knows of the device, without a member. `before`: the complete assessment of the part before, whose product this
    part is made over."""
    planned = runs_of(part, known)
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = sorted(p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name))
    out: dict = {"step": f"s5_{part}", "runs_planned": len(planned), "runs": [],
                 "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why)); return out

    if part > 1 and (before is None or before["state"] != "complete" or before["step"] != f"s5_{part - 1}"):
        halted(f"part {part - 1} is not complete when its stored runs are taken again" + (f": {before['why'][0]}" if before and before.get("why") else ""))
        if not names:                                       # nothing of this part was run: it has not begun, which is no halt
            out["state"] = "waits"
        return out
    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > len(planned):
        return halted(f"{len(names)} run directories for {len(planned)} runs")
    bases, problems = sets(root, built)
    if problems:
        return halted(*problems)
    if part == 2:
        known = dict(known, candidates={"frames_with_candidates": before["closing"]["frames_with_candidates"]})
    held: dict[str, dict] = {}
    for k, (member, share) in enumerate(planned):
        if member not in held:                              # every member's file is asked for, whether it was run yet or not
            held[member] = declared(root, bases[member])
            if held[member]["problems"]:
                return halted(*[f"{member}: {p}" for p in held[member]["problems"]])
        if k >= len(names):
            continue
        its = dict(known, member=member)
        try:
            exp = s1a_run.with_plan(st.set_of(member), bases[member], share, its)
        except ValueError as e:
            return halted(f"no plan can be made for {names[k]}: {e}")
        r = read_run(root / names[k], member, share, exp, its, held[member])
        out["runs"].append(r)
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{names[k]}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < len(planned) else "complete"
    out["made_with"] = {"image_sha256": held[planned[0][0]]["image_sha256"], "image_from": held[planned[0][0]]["image_from"],
                        "designs": {m: h["design_sha256"] for m, h in held.items()}}
    if len(names) < len(planned):
        member, share = planned[len(names)]
        try:                                                # "go on" is said only where the next run can be planned
            s1a_run.with_plan(st.set_of(member), bases[member], share, dict(known, member=member))
        except ValueError as e:
            return halted(f"the next run cannot be planned: {e}")
        out.update(state="go on", next_run=len(names), next_member=member, next_share=share)
        return out
    try:
        frames = together(out["runs"])
        closing = (close_1(frames, known) if part == 1 else close_2(frames, before["closing"]["_found"]) if part == 2
                   else close_3(frames, before["closing"]["_cells"]["table"], known))
    except ValueError as e:
        closing = {"problems": [f"the runs cannot be put together: {e}"]}
    closing["bit_5"] = {r["dir"]: len(r["bit_5_shown_after_records"]) for r in out["runs"] if r["bit_5_shown_after_records"]}
    out["closing"] = closing
    if closing["problems"]:
        return halted(*closing["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment without frames and lists of places: what is written beside the runs as chain.json."""
    b = {**a, "runs": [{k: v for k, v in r.items() if not k.startswith("_")} for r in a["runs"]]}
    if "closing" in a:
        b["closing"] = {k: v for k, v in a["closing"].items() if not k.startswith("_") and k != "frames_with_candidates"}
    return b


def product(part: int, a: dict, known: dict) -> dict:
    """What a complete chain found, as it is written out. Half-open (proposal.md, section 3): which site, which LUT and which
    address a cell is, and what a member holds, is what our own design put there."""
    c = a["closing"]
    head = {"schema": "lut_map" if part == 2 else f"s5_{part}_{PRODUCT[part][:-len('.json')]}", "schema_version": 1, "label": "half-open", "design": known.get("name"),
            "runs": [{"dir": r["dir"], "member": r["member"], "share": r["share"], "result_sha256": r["result_sha256"]} for r in a["runs"]], "outcome": c["outcome"]}
    if part == 1:
        rows: dict[tuple[int, int], list[list[int]]] = {}
        for (far, w, bit), inverted in c["_found"].items():
            rows.setdefault((far, w), [[], []])[int(inverted)].append(bit)
        return {**head, "what": "bits of configuration memory that read one way with every cell of the 512 LUTs of the design zero and the other way with every "
                                "cell one (docs/s5_plan.md, section 4). Which of them is a cell, and of which LUT, is not said here: a bit that hangs on an odd "
                                "number of cells is among them.",
                **{k: c[k] for k in ("candidates", "candidates_inverted", "cells_in_the_design", "reads_a_run_of_part_2", "frames_with_candidates", "columns")},
                "places": [{"far": f"{far:#010x}", "word": w, "bits": sorted(x[0]), "bits_inverted": sorted(x[1])} for (far, w), x in sorted(rows.items())]}
    if part == 2:
        x = c["_cells"]
        sites = known["lut"]["sites"]
        luts = []
        for lut in range(st.LUTS):
            its = [x["table"][st.DEPTH * lut + a] for a in range(st.DEPTH)]
            luts.append({"lut": lut, "site": sites[lut // 4]["name"], "position": sites[lut // 4]["positions"][lut % 4],
                         "places": [[f"{p[0]:#010x}", p[1], p[2]] for p, _ in its], "inverted": [a for a, (_, i) in enumerate(its) if i]})
        return {**head, "what": "the place in configuration memory of each of the 64 cells of 512 ordinary LUTs: places[a] is the cell of address a, as the address "
                                "the device named, a word of the frame read there (0 the first) and a bit of that word (0 the least significant). Each is the one "
                                "candidate that spelled the cell's number under d0 to d14 and read what the cell holds under w1 to w15. A site's and a position's name "
                                "is the design's own record of what was placed where, not something the device showed.",
                **{k: v for k, v in c.items() if not k.startswith("_") and k not in ("problems", "outcome", "bit_5")}, "luts": luts,
                "false": [dict(written(p), spelled=n, parted_by=by) for p, n, by in x["false"]]}
    return {**head, "what": "the table of part 2 held to a member it was not made from, all of block type 0 read.",
            **{k: c[k] for k in ("member", "cells", "as_the_table_says", "wrong", "not_read", "holds")}}


def stands(part: int, root: Path, a: dict, known: dict, committed=committed) -> str:
    """Why the next part may not be run on what is stored of this one, or "": complete when taken again, its product
    the file its runs give, and the directory in git as it stands."""
    if a["state"] != "complete":
        return f"part {part} is {a['state']}, not complete, when its stored runs are taken again" + (f": {a['why'][0]}" if a.get("why") else "")
    try:
        stored = json.loads((root / PRODUCT[part]).read_text())
    except (OSError, ValueError):
        return f"{PRODUCT[part]} of part {part} is not there as a file that can be read"
    if stored != json.loads(json.dumps(product(part, a, known))):
        return f"{PRODUCT[part]} of part {part} is not what its stored runs give when they are taken again"
    return committed(root)


def drive(part: int, root: Path, built: dict[str, dict], known: dict, runner, before: dict | None = None, before_stands: str = "", max_new: int | None = None,
          say=lambda *_: None, committed=committed, refuses=lambda member, share, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(member, share,
    out)` makes a run and leaves its files in `out`. After every run the whole chain is assessed again from what is
    stored. Until a run may be made the chain is "held", which is not a halt; "blocked" beside it says that a run could
    not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(part, root, built, known, before)
        path = root / PRODUCT[part]
        if a["state"] == "complete":
            path.write_text(json.dumps(product(part, a, known), indent=None if part == 2 else 1, separators=(",", ":") if part == 2 else None) + "\n")
        elif path.exists():                                 # of an earlier look at these runs, which no longer stands
            path.unlink()
            say(f"{path.name} taken away: the chain is not complete as it is stored now")
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            say(f"{last['dir']}: {last['member']}" + ("" if last["share"] is None else f", share {last['share']}") + f", {last.get('frames', '?')} frames — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        member, share, out = a["next_member"], a["next_share"], root / f"run{a['next_run']:02d}"
        bases, _ = sets(root, built)
        blocked = False
        why = f"no run of part {part}: {before_stands}" if before_stands else ""
        if not why and part == 1 and a["runs"]:
            why = committed(root / "run00")
            why = why and f"no second run before the first is committed: {why}"
        if not why:
            why = ready(root, bases[member]) or refuses(member, share, out)
            why, blocked = why and f"nothing was sent: {why}", bool(why)
        if not why:
            if not a["runs"]:                               # what every run of this chain is made with, kept with them before the first
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
                for m, base in built.items():
                    (root / kept_name(m)).write_text(json.dumps(base, indent=1) + "\n")
            try:
                runner(member, share, out)
            except RuntimeError as e:                       # the runner could not begin (the board did not come up fresh): nothing was run
                why, blocked = str(e), True
        if why:
            a["held"] = why
            if blocked:
                a["blocked"] = True
            (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
            return a
        out.mkdir(exist_ok=True)                            # a run that left nothing behind is a run directory without a record: a halt
        added += 1


def arguments(member: str, share: int | None, out: Path) -> list[str]:
    return ["--stage", st.set_of(member), *([] if share is None else ["--share", str(share)]), "--out", str(out)]


def refusal(member: str, share: int | None, out: Path) -> str:
    """What the run script says if it would refuse this run into this directory, from its own dry run, which sends
    nothing and makes nothing."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *arguments(member, share, out), "--dry-run"], capture_output=True, text=True)
    return "" if r.returncode == 0 else "the run script refuses the run (" + ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1] + ")"


def board_runner(root: Path):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(member: str, share: int | None, out: Path) -> None:
        came_up_fresh(UB, out.name)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *arguments(member, share, out), "--go"], capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def known_of_the_device() -> dict:
    """What the chains are held to on the device: what the run script gives the judge of a member read whole, without the
    member."""
    return {k: v for k, v in s1a_run.known_for(st.set_of(st.CONFIRMS)).items() if k != "member"}


def up_to(part: int, dirs: dict[int, Path], known: dict, committed=committed) -> tuple[dict | None, str]:
    """The assessment of the part before this one, every part before it taken again as well, and why it does not stand."""
    a, why = None, ""
    for p in range(1, part):
        a = assess(p, dirs[p], built_sets(p), known, a)
        why = stands(p, dirs[p], a, known, committed)
        if why:
            break
    return a, why


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", type=int, choices=(1, 2, 3))
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    root, known = a.dir or DIRS[a.part], known_of_the_device()
    before, why = up_to(a.part, DIRS, known)
    if not a.go:
        state = assess(a.part, root, built_sets(a.part), known, before)
    elif why:
        print(f"HELD: no run of part {a.part}: {why}")
        return 1
    else:
        state = drive(a.part, root, built_sets(a.part), known, board_runner(root), before, max_new=a.max_new, say=lambda line: print(line, flush=True), refuses=refusal)
    print(json.dumps({k: v for k, v in brief(state).items() if k not in ("runs", "made_with")}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
