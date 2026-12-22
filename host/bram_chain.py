#!/usr/bin/env python3
"""BRAM.1 to BRAM.4 as four chains of runs — docs/bram_plan.md, sections 4, 5 and 11.

    bram_chain.py STEP               say where the chain of that step stands; touches no serial port, writes nothing
    bram_chain.py STEP --go          go on with it on the board, run after run, until it is complete, held or halted
    bram_chain.py STEP --go --max-new N        and add at most N runs

STEP is 1, 2, 3 or 4; `--dir DIR` names another directory than the step's own.

    1    evidence/bram_1b_17A6   as loaded, as loaded with the memories' clock stopped, zero and one, all of block
                                 type 1: four runs. Writes candidates.json
    2    evidence/bram_2_17A6    d0 to d21, then w1 to w18, over the frames with candidates. Writes table.json, table.bin
    3    evidence/bram_3_17A6    w19, all of block type 1: three runs. Writes confirmed.json
    4    evidence/bram_4_17A6    w1 while the design reads its memories, over the frames with candidates. Writes in_use.json

The state of a chain is its stored runs and nothing else. Each run is taken from its files and judged again from its
raw words, against the plan of that run, before it is relied on; what its record must show of the image, the
bitstream and both lists is what the chain of S2.3 asks. What a step makes of its runs is worked out from the frames
in their results, with host/bram_decode.py.

**What stands between the runs.**

  * The first run of step 1 is made alone: no second before it is committed to git as it stands.
  * A run of a step is made only where every step before it is complete when its stored runs are taken again, its
    product is what they give, and its directory is committed: **the table is in git before the content that
    confirms it is read**.
  * Every run must read CTL0 as the runs of S2.2 did.
  * **The sets are kept with the runs**: before a chain's first run the set of every run of the step is copied beside
    them, with the image. The runs are held to these from then on; they must be the sets the build writes in every
    word but the three that say which image it is.

**What halts a chain**, beside a run that is not as planned — and a run in which a memory is not what it was after its
frames were read is one, which is an answer of the device and no fault of a program (section 4, outcome 2). **An
output that moved while the frames were read, with every check of the cells as before them, halts nothing**: it is
told, state by state, in the run and in what the step writes (sections 15 and 16; the first run of BRAM.1 as it was
first planned, which halted on it, stays in evidence/bram_1_17A6 as it was stored and is no run of these chains). In step
1, no bit that follows the content, or one that follows in a column where no memory can be (outcome 6), or frames
with candidates that take more runs than the step has sets; in step 2, a cell with no claimant or with more than one;
in step 3, a cell that does not read as the table says, under w19 or as loaded. Fewer candidates than cells halt
nothing in step 1: the outcome says so, and whether step 2 is made is the owner's word, as it is in any case. Nothing
the design counts in step 4 halts: either answer is a result (section 5).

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
import bram_decode as dec  # noqa: E402
import bram_judge  # noqa: E402
import bram_states as st  # noqa: E402
import s1a_run  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, crc, declared, ready  # noqa: E402
from s2_3_chain import bound  # noqa: E402

DIRS = {1: st.CANDIDATES.parent, 2: ROOT / "evidence" / "bram_2_17A6", 3: ROOT / "evidence" / "bram_3_17A6", 4: ROOT / "evidence" / "bram_4_17A6"}
PRODUCT = {1: st.CANDIDATES.name, 2: "table.json", 3: "confirmed.json", 4: "in_use.json"}
TABLE_FILE = "table.bin"                                         # beside table.json: the places, four bytes a cell
IMAGE_WORDS = ("image_sha256", "image_crc32", "image_bytes")     # the only words in which a set kept with the runs may differ from the build's
WITHOUT_A_MEMORY = (0, 1)                                        # the columns of a row of block type 1 that read all zero under the carrier (S1b.4): a
#                                                                  bit that follows the content there halts step 1 (section 4, outcome 6)
LISTED = dec.LISTED
IN_USE = f"{st.IN_USE}, in use"                                  # the name of the one state of step 4


def cells_of(known: dict) -> int:
    ram = known["ram"]
    return len(ram["sites"]) * ram["words"] * ram["width"]


def addresses(known: dict) -> dict[int, tuple]:
    """Every address of block type 1 in the census, with its column: (half, row, column)."""
    return {int(e["far"], 16): (e["half"], e["row"], e["column"]) for e in known["census"]["entries"] if e["block_type"] == st.BLOCK_TYPE}


def runs_of(step: int, known: dict) -> list[str]:
    """The runs of a step in order, each by the name of its set."""
    n = len(st.runs(step, known, known["census"], known.get("candidates")))
    if n > st.RUNS_MAX[step]:
        raise ValueError(f"BRAM.{step} would be {n} runs; the run script has sets for {st.RUNS_MAX[step]}")
    return [st.set_of(step, k) for k in range(n)]


def built_sets(step: int) -> dict[str, dict]:
    """The sets of a step as the build writes them, one for each run it may have."""
    return {name: json.loads(s1a_run.STAGES[name]["expected"].read_text()) for name, (s, _) in st.SETS.items() if s == step}


def kept_name(name: str) -> str:
    return f"expected_{name}.json"


def sets(root: Path, built: dict[str, dict]) -> tuple[dict[str, dict], list[str]]:
    """The sets the runs under `root` are held to — the ones kept with them; the build's where none is kept — and why
    they cannot be had. All of a chain name one image."""
    out, problems = {}, []
    kept = [m for m in built if (root / kept_name(m)).exists() or (root / kept_name(m)).is_symlink()]
    if kept and len(kept) != len(built):
        problems.append(f"the sets of {len(kept)} of the step's {len(built)} runs are kept with the runs, not of all")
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
        problems.append("the sets of the step do not name one image")
    return out, problems


def read_run(d: Path, name: str, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan
    of that run (`exp`: its set with the plan's lists). Everything found wanting is listed in "problems"; the frames
    of a run with none are under "_frames", a state an entry, and what the judge found of the memories under "memory"."""
    layout = bram_judge.SETS[name]
    out: dict = {"dir": d.name, "set": name, "kind": layout.KIND, "problems": []}
    bad = out["problems"].append
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError):
        bad("there is no run record"); return out
    if not isinstance(rec, dict):
        bad("the run record is not a record"); return out
    if rec.get("stage") != name:
        bad(f"the run record is of stage {rec.get('stage')}, not {name}")
    plan = rec.get("plan") if isinstance(rec.get("plan"), dict) else {}
    if (plan.get("kind"), plan.get("share")) != (layout.KIND, None):
        bad(f"the run is {plan.get('kind')}, share {plan.get('share')}; the chain plans {layout.KIND} for it")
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
    v = json.loads(json.dumps(layout.judge(words, known, s1a_run.planned_words(exp))))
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
    if v["verdict"] == "PASS" and run.get("kind") != layout.KIND:
        bad(f"the result is of {run.get('kind')}: not the run the chain plans here")
    out.update(states=run.get("states"), reads=exp["plan"]["reads"], frames=v.get("frames_read"), first=exp["plan"]["first"], last=exp["plan"]["last"],
               ctl0=(v.get("registers", {}).get("CTL0", {}) or {}).get("value"), die=(v.get("pl") or {}).get("die"), memory=v.get("memory"))
    if not out["problems"] and out["ctl0"] != known.get("ctl0_in_s2_2"):
        bad(f"CTL0 read {out['ctl0']} in this run and {known.get('ctl0_in_s2_2')} in the runs of S2.2")
    if not out["problems"]:
        out["_frames"] = bram_judge.frames(words)
        if len(out["_frames"]) != len(out["states"] or []):
            bad("the result has not a state's frames for each state of the run")
        else:
            out["bit_5_shown_after_reads"] = {s: sum(f["bit_5"].values()) for s, f in zip(out["states"], out["_frames"])}
    return out


def together(runs: list[dict]) -> dict[str, dict[int, list[int]]]:
    """The frames of each state, from all the runs that read it."""
    out: dict[str, dict[int, list[int]]] = {}
    for r in runs:
        for state, got in zip(r["states"], r["_frames"]):
            its = out.setdefault(state, {})
            if set(its) & set(got["frames"]):
                raise ValueError(f"two runs read one frame under {state}")
            its.update(got["frames"])
    return out


def close_1(frames: dict, known: dict) -> dict:
    """What the three states together say: the candidates, by frame and by column of the census; what else the frames
    hold; and how many runs step 2 would be."""
    where = addresses(known)
    problems: list[str] = []
    for m in (st.AS_LOADED, st.STOPPED) + st.UNIFORM:
        if set(frames.get(m, {})) != set(where):
            problems.append(f"under {m} {len(frames.get(m, {}))} addresses were read; block type {st.BLOCK_TYPE} has {len(where)} in the census")
    if problems:
        return {"problems": problems}
    found = dec.candidates(frames["zero"], frames["one"])
    n, inverted = dec.count(found)
    cells = cells_of(known)
    by_column: dict[tuple, int] = {}
    for far, (m, _) in found.items():
        by_column[where[far]] = by_column.get(where[far], 0) + m.bit_count()
    outcome = ("4: no candidate" if not n else f"4: fewer candidates ({n}) than the design has cells ({cells})" if n < cells
               else f"3: as many candidates as the design has cells ({n}), or more: {n - cells} more")
    if inverted:
        outcome += f"; 5: {inverted} of them inverted"
    if not n:
        problems.append("nothing follows the content of the memories")
    elsewhere = {c: k for c, k in by_column.items() if c[2] in WITHOUT_A_MEMORY}
    if elsewhere:
        outcome += "; 6: and candidates in a column where no memory is expected"
        problems.append(f"{len(elsewhere)} column(s) of the census in which no memory is expected hold candidates: "
                        + ", ".join(f"{c[0]} half, row {c[1]}, column {c[2]}: {k}" for c, k in sorted(elsewhere.items())[:LISTED]))
    with_them = {"frames_with_candidates": {f"{far:#010x}": m.bit_count() for far, (m, _) in sorted(found.items())}}
    runs_2 = None
    if n:
        try:
            runs_2 = len(runs_of(2, dict(known, candidates=with_them)))
        except ValueError as e:
            problems.append(f"step 2 cannot be planned over the frames with candidates: {e}")
    unlike = sorted(far for far in where if frames[st.STOPPED][far] != frames[st.AS_LOADED][far])
    stopped = {"frames": len(where), "frames_unlike_those_read_with_the_clock_going": len(unlike), "the_first": [f"{far:#010x}" for far in unlike[:LISTED]]}
    return {"problems": problems, "outcome": outcome, "candidates": n, "candidates_inverted": inverted, "cells_in_the_design": cells,
            "frames_read": len(where), "runs_of_step_2": runs_2, "as_loaded_with_the_clock_stopped": stopped, **with_them,
            "columns": [{"half": c[0], "row": c[1], "column": c[2], "candidates": k} for c, k in sorted(by_column.items())],
            "what_else_the_frames_hold": dec.others(found, {m: frames[m] for m in (st.AS_LOADED,) + st.UNIFORM}), "_found": found, "_as_loaded": frames[st.AS_LOADED]}


def close_2(frames: dict, found: dict, known: dict) -> dict:
    """What the digits and the words say of the candidates: the table, or which cells have none."""
    x = dec.cells(known, found, frames)
    problems: list[str] = []
    if x["without"]:
        problems.append(f"{x['without']} cell(s) have no place, the first {x['without_first'][:4]}")
    if x["several"]:
        problems.append(f"{x['several']} cell(s) have more than one claimant after {dec.ASKED[-1]}, the first {x['several_first'][0]['cell']}")
    return {"problems": problems, "outcome": f"7: one place for each of the {x['cells']} cells" if not problems else "8: not every cell has one place",
            **{k: x[k] for k in ("candidates", "cells", "cells_claimed_after_the_digits", "cells_with_one_place", "cells_inverted", "false_claimants", "spelled_no_cell",
                                 "without", "without_first", "several", "several_first")},
            "cells_by_claims_after_the_digits": {str(k): v for k, v in x["cells_by_claims_after_the_digits"].items()},
            "false_claimants_parted_by": {m: x["false_parted_by"][m] for m in dec.ASKED if m in x["false_parted_by"]}, "false_claimants_first": x["false"],
            "what_else_the_frames_hold": dec.others(found, frames), "_table": x["table"]}


def close_3(frames: dict, table, as_loaded: dict, known: dict) -> dict:
    """The table held to w19, all of block type 1 read, and to the frames step 1 stored as loaded."""
    whole, where = frames.get(st.CONFIRMS, {}), addresses(known)
    problems = [] if set(whole) == set(where) else [f"{len(whole)} addresses were read; block type {st.BLOCK_TYPE} has {len(where)} in the census"]
    c = dec.confirmed(known, table, whole, st.CONFIRMS)
    loaded = dec.confirmed(known, table, as_loaded, st.LOADED_WITH)
    for what, x in ((f"under {st.CONFIRMS}", c), ("as loaded", loaded)):
        if not x["holds"]:
            problems.append(f"{what} {x['wrong']} cell(s) do not read as the table says, {x['not_read']} were not read, of {x['cells']} with a place: "
                            f"{(x['wrong_first'] + x['not_read_first'])[:LISTED]}")
    return {"problems": problems, "outcome": f"9: all {cells_of(known)} cells read as the table says, under {st.CONFIRMS} and as loaded" if not problems
            else "a contradiction to the table", "confirmed": c, "as_loaded": loaded}


def close_4(frames: dict, table, runs: list[dict], known: dict) -> dict:
    """What the design counted while its memories were read, and the frames of that time held to the table."""
    during = frames.get(IN_USE, {})
    held = dec.held_to(known, table, during, st.IN_USE)
    problems = [f"{held['not_read']} cell(s) of the table lie in frames this step did not read"] if held["not_read"] else []
    seen = [(r["memory"] or {}).get("in_use") or {} for r in runs]
    unlike = sum(x.get("found_unlike") or 0 for x in seen)
    return {"problems": problems, "outcome": ("nothing differs: a design that reads its block RAM was not disturbed by this readback" if not unlike
                                              else f"the design found {unlike} word(s) unlike the content while the frames were read"),
            "passes_of_the_design_over_its_memories": sum(x.get("passes") or 0 for x in seen), "words_the_design_found_unlike": unlike,
            "the_memories_held_the_content_afterwards": all(x.get("what_the_memories_hold_afterwards_is_the_content") for x in seen),
            "by_run": {r["dir"]: x for r, x in zip(runs, seen)}, "frames_held_to_the_table": held}


def assess(step: int, root: Path, built: dict[str, dict], known: dict, before: dict[int, dict] | None = None) -> dict:
    """Where the chain of a step stored under `root` stands: every run in order, each with the decision taken after it,
    and then "go on" (with the next run), "complete", "halted" (with the reasons), or "waits": nothing was run and a
    step before is not complete. `known`: what the run script knows of the device, without a run. `before`: the
    complete assessments of the steps before, by step, over whose products this step is made."""
    before = before or {}
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = sorted(p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name))
    out: dict = {"step": f"bram_{step}", "runs_planned": None, "runs": [],
                 "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why)); return out

    for s in range(1, step):
        b = before.get(s)
        if b is None or b["state"] != "complete" or b["step"] != f"bram_{s}":
            halted(f"step {s} is not complete when its stored runs are taken again" + (f": {b['why'][0]}" if b and b.get("why") else ""))
            if not names:                                   # nothing of this step was run: it has not begun, which is no halt
                out["state"] = "waits"
            return out
    if step in (2, 4):
        known = dict(known, candidates={"frames_with_candidates": before[1]["closing"]["frames_with_candidates"]})
    try:
        planned = runs_of(step, known)
    except ValueError as e:
        return halted(f"the step cannot be planned: {e}")
    out["runs_planned"] = len(planned)
    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > len(planned):
        return halted(f"{len(names)} run directories for {len(planned)} runs")
    bases, problems = sets(root, {name: built[name] for name in planned})
    if problems:
        return halted(*problems)
    held: dict[str, dict] = {}
    for k, name in enumerate(planned):
        held[name] = declared(root, bases[name])            # every run's file is asked for, whether it was run yet or not
        if held[name]["problems"]:
            return halted(*[f"{name}: {p}" for p in held[name]["problems"]])
        if k >= len(names):
            continue
        its = dict(known, bram_run=bram_judge.SETS[name].KIND)
        try:
            exp = s1a_run.with_plan(name, bases[name], None, its)
        except ValueError as e:
            return halted(f"no plan can be made for {names[k]}: {e}")
        r = read_run(root / names[k], name, exp, its, held[name])
        dies = {str(x["die"]) for s in range(1, step) for x in before[s]["runs"]} | {str(x["die"]) for x in out["runs"]}
        if not r["problems"] and dies - {str(r["die"])}:   # of the runs before it, and of the steps this one is made over
            r["problems"].append(f"the runs do not name one die: {sorted(dies | {str(r['die'])})}")
        out["runs"].append(r)
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{names[k]}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < len(planned) else "complete"
    out["made_with"] = {"image_sha256": held[planned[0]]["image_sha256"], "image_from": held[planned[0]]["image_from"], "design_sha256": held[planned[0]]["design_sha256"]}
    if len(names) < len(planned):
        name = planned[len(names)]
        try:                                                # "go on" is said only where the next run can be planned
            s1a_run.with_plan(name, bases[name], None, dict(known, bram_run=bram_judge.SETS[name].KIND))
        except ValueError as e:
            return halted(f"the next run cannot be planned: {e}")
        out.update(state="go on", next_run=len(names), next_set=name)
        return out
    try:
        frames = together(out["runs"])
        closing = (close_1(frames, known) if step == 1 else close_2(frames, before[1]["closing"]["_found"], known) if step == 2
                   else close_3(frames, before[2]["closing"]["_table"], before[1]["closing"]["_as_loaded"], known) if step == 3
                   else close_4(frames, before[2]["closing"]["_table"], out["runs"], known))
    except ValueError as e:
        closing = {"problems": [f"the runs cannot be put together: {e}"]}
    closing["bit_5_shown_after_reads"] = {}
    for r in out["runs"]:
        for state, k in r["bit_5_shown_after_reads"].items():
            closing["bit_5_shown_after_reads"][state] = closing["bit_5_shown_after_reads"].get(state, 0) + k
    closing["the_reads_left_the_memories_alone"] = all((r["memory"] or {}).get("left_alone_by_the_reads") for r in out["runs"]) if step != 4 else None
    closing["an_output_moved"] = {}                         # by state, in how many of the runs that had the state the design said so, and in how many runs it was
    for r in out["runs"]:
        moved = (r["memory"] or {}).get("an_output_moved_in") or []
        for state in r["states"]:
            its = closing["an_output_moved"].setdefault(state, {"runs": 0, "of": 0})
            its["of"] += 1
            its["runs"] += state in moved
    out["closing"] = closing
    if closing["problems"]:
        return halted(*closing["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment without frames, places and tables: what is written beside the runs as chain.json."""
    b = {**a, "runs": [{k: v for k, v in r.items() if not k.startswith("_")} for r in a["runs"]]}
    if "closing" in a:
        b["closing"] = {k: v for k, v in a["closing"].items() if not k.startswith("_") and k != "frames_with_candidates"}
    return b


def product(step: int, a: dict, known: dict) -> tuple[dict, bytes | None]:
    """What a complete chain found, as it is written out, and beside the table its places. Half-open (proposal.md,
    section 3): which site and which address a cell is, and what a content holds, is what our own design put there."""
    c = a["closing"]
    head = {"schema": "bram_map" if step == 2 else f"bram_{step}_{PRODUCT[step][:-len('.json')]}", "schema_version": 1, "label": "half-open", "design": known.get("name"),
            "runs": [{"dir": r["dir"], "set": r["set"], "states": r["states"], "result_sha256": r["result_sha256"]} for r in a["runs"]], "outcome": c["outcome"],
            "the_reads_left_the_memories_alone": c["the_reads_left_the_memories_alone"], "an_output_moved": c["an_output_moved"],
            "bit_5_shown_after_reads": c["bit_5_shown_after_reads"]}
    plain = {k: v for k, v in c.items() if not k.startswith("_") and k not in ("problems", "outcome", "bit_5_shown_after_reads", "the_reads_left_the_memories_alone",
                                                                               "an_output_moved")}
    if step == 1:
        return {**head, "what": "bits of configuration memory of block type 1 that read one way with every cell of the design's block RAMs zero and the other way "
                                "with every cell one (docs/bram_plan.md, section 3). Which of them is a cell, and of which memory, is not said here: a bit that "
                                "hangs on an odd number of cells is among them. `an_output_moved`: by state, in how many runs the design said that an output "
                                "of a memory had moved while the frames were read and none was enabled; every check of the cells was as before the frames in "
                                "every run. `places`: for each frame, which bits follow and which of those inverted — each a "
                                "number in hexadecimal whose bit 32 x word + bit is that bit of the frame, a word of the frame counted from 0 as it was read and a "
                                "bit of it from the least significant.",
                **plain, "places": dec.masks(c["_found"])}, None
    if step == 2:
        frames, raw = dec.table_file(c["_table"])
        ram = known["ram"]
        return {**head, "what": "the place in configuration memory of each content cell of the design's block RAMs. The places are in the file named here, four "
                                "bytes a cell, least significant first; cell number (site x words + address) x width + bit, the site counted as `sites` lists "
                                "them, the address and the bit as the design's port has them (bits 0 to 31 the data, 32 to 35 the parity). In the four bytes: "
                                "bit 0, whether the place reads inverted; bits 1 to 12, the bit of the frame (32 x word + bit, a word of the frame counted from "
                                "0 as it was read, a bit from the least significant); from bit 13 up, which of `frames`, counted from 0. All ones: no place. "
                                "Each place is the one candidate that spelled the cell's number under d0 to d21 and read what the cell holds under w1 to w18. A "
                                "site's name is the design's own record of what was placed where, not something the device showed.",
                **plain, "words": ram["words"], "width": ram["width"], "sites": [s["name"] for s in ram["sites"]],
                "table": {"file": TABLE_FILE, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, "frames": [f"{far:#010x}" for far in frames]}, raw
    if step == 3:
        return {**head, "what": "the table of step 2 held to a content it was not made from, all of block type 1 read, and to the frames step 1 stored with the "
                                "memories as the bitstream loaded them.", **plain}, None
    return {**head, "what": "one content read while the design read its own memories over and over and held every word to the content (docs/bram_plan.md, "
                            "section 5): what the design counted, and the frames of that time held to the table.", **plain}, None


def stands(step: int, root: Path, a: dict, known: dict, committed=committed) -> str:
    """Why the next step may not be run on what is stored of this one, or "": complete when taken again, its product
    the file its runs give, and the directory in git as it stands."""
    if a["state"] != "complete":
        return f"step {step} is {a['state']}, not complete, when its stored runs are taken again" + (f": {a['why'][0]}" if a.get("why") else "")
    made, raw = product(step, a, known)
    try:
        stored = json.loads((root / PRODUCT[step]).read_text())
    except (OSError, ValueError):
        return f"{PRODUCT[step]} of step {step} is not there as a file that can be read"
    if stored != json.loads(json.dumps(made)):
        return f"{PRODUCT[step]} of step {step} is not what its stored runs give when they are taken again"
    if raw is not None:
        try:
            if (root / TABLE_FILE).read_bytes() != raw:
                return f"{TABLE_FILE} of step {step} is not what its stored runs give when they are taken again"
        except OSError:
            return f"{TABLE_FILE} of step {step} is not there as a file that can be read"
    return committed(root)


def write_out(step: int, root: Path, a: dict, known: dict, say=lambda *_: None) -> None:
    """The product of a complete chain beside its runs; of one that is not complete, none — what an earlier look at
    these runs left is taken away."""
    files = [root / PRODUCT[step]] + ([root / TABLE_FILE] if step == 2 else [])
    if a["state"] == "complete":
        made, raw = product(step, a, known)
        files[0].write_text(json.dumps(made, indent=1) + "\n")
        if raw is not None:
            files[1].write_bytes(raw)
        return
    for path in files:
        if path.exists():
            path.unlink()
            say(f"{path.name} taken away: the chain is not complete as it is stored now")


def drive(step: int, root: Path, built: dict[str, dict], known: dict, runner, before: dict[int, dict] | None = None, before_stands: str = "", max_new: int | None = None,
          say=lambda *_: None, committed=committed, refuses=lambda name, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(name, out)`
    makes the run of a set and leaves its files in `out`. After every run the whole chain is assessed again from what
    is stored. Until a run may be made the chain is "held", which is not a halt; "blocked" beside it says that a run
    could not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(step, root, built, known, before)
        write_out(step, root, a, known, say)
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            say(f"{last['dir']}: {last['kind']}, {last.get('frames', '?')} frames — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        name, out = a["next_set"], root / f"run{a['next_run']:02d}"
        planned = [st.set_of(step, k) for k in range(a["runs_planned"])]
        bases, _ = sets(root, {n: built[n] for n in planned})
        blocked = False
        why = f"no run of step {step}: {before_stands}" if before_stands else ""
        if not why and step == 1 and a["runs"]:
            why = committed(root / "run00")
            why = why and f"no second run before the first is committed: {why}"
        if not why:
            why = ready(root, bases[name]) or refuses(name, out)
            why, blocked = why and f"nothing was sent: {why}", bool(why)
        if not why:
            if not a["runs"]:                               # what every run of this chain is made with, kept with them before the first
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
                for n in planned:
                    (root / kept_name(n)).write_text(json.dumps(built[n], indent=1) + "\n")
            try:
                runner(name, out)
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


def arguments(name: str, out: Path) -> list[str]:
    return ["--stage", name, "--out", str(out)]


def refusal(name: str, out: Path) -> str:
    """What the run script says if it would refuse this run into this directory, from its own dry run, which sends
    nothing and makes nothing."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *arguments(name, out), "--dry-run"], capture_output=True, text=True)
    return "" if r.returncode == 0 else "the run script refuses the run (" + ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1] + ")"


def board_runner(root: Path):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(name: str, out: Path) -> None:
        came_up_fresh(UB, out.name)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *arguments(name, out), "--go"], capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def known_of_the_device() -> dict:
    """What the chains are held to on the device: what the run script gives the judge of a run of step 1, without the
    run."""
    return {k: v for k, v in s1a_run.known_for(st.set_of(1, 0)).items() if k != "bram_run"}


def up_to(step: int, dirs: dict[int, Path], known: dict, committed=committed) -> tuple[dict[int, dict], str]:
    """The assessments of the steps before this one, each taken again, and why the first of them that does not stand
    does not."""
    before: dict[int, dict] = {}
    for s in range(1, step):
        before[s] = assess(s, dirs[s], built_sets(s), known, before)
        why = stands(s, dirs[s], before[s], known, committed)
        if why:
            return before, why
    return before, ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", type=int, choices=st.STEPS)
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    root = a.dir or DIRS[a.step]
    try:
        known = known_of_the_device()
        built = built_sets(a.step)
        before, why = up_to(a.step, DIRS, known)
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the steps cannot be had: {e}"); return 2
    if not a.go:
        state = assess(a.step, root, built, known, before)
    elif why:
        print(f"HELD: no run of step {a.step}: {why}")
        return 1
    else:
        state = drive(a.step, root, built, known, board_runner(root), before, max_new=a.max_new, say=lambda line: print(line, flush=True), refuses=refusal)
    print(json.dumps({k: v for k, v in brief(state).items() if k not in ("runs", "made_with")}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
