#!/usr/bin/env python3
"""S5.4 as a chain of its fourteen runs — docs/s5_plan.md, sections 5 and 19.

    s5_4_chain.py                      say where the chain stands; touches no serial port, writes nothing
    s5_4_chain.py --go [--max-new N]   go on with it on the board, run after run, until it is complete, held or halted
    --dir DIR                          another directory than evidence/s5_4_17A6

The state of the chain is its stored runs and nothing else. Each run is taken from its files and judged again from its
raw words, against the plan of that run, before it is relied on; what its record must show — the image, the design,
the three lists, the word for COR1 — is what the chain of S4.3 asks.

**Run 0 is made alone.** It holds the first writes to an ordinary LUT. No further run is started before DIR/run00 is
committed to git as it stands; until then the chain is "held", which is not a halt.

Then run after run, as long as each went through, passes, has every cell of its table following, showed no bit of the
status that no clean run has shown, **showed bit 5 after every record it was said for and after no other**
(host/s5_4_judge.py; a record of which nothing can be said halts it too), and read STAT and COR0 as run 0 did. A run in
which one of the last three is otherwise is a passing run, and the chain halts at it: going on is the owner's to say.

**Anything else halts it, and nothing is run again**: a run directory that does not hold a passing run stays where it is
until someone has looked and moved it. After a halt in a run that wrote, the board is switched off and on by hand
before anything else is done with it: the chain says so and does nothing about it.

The sets are kept with the runs, with the image, before the first is made, and the runs are held to these from then on.

It is complete when the fourteen runs are stored and their tables together are the 344 cells of the rule, each once and
following. Then the table is written (DIR/write_table.json)."""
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
import s5_4_judge  # noqa: E402
import s5_4_states as st  # noqa: E402
import status_seen  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, crc, declared, ready  # noqa: E402
from s4_3_chain import bound  # noqa: E402

DIR = ROOT / "evidence" / "s5_4_17A6"
TABLE = "write_table.json"
IMAGE_WORDS = ("image_sha256", "image_crc32", "image_bytes")     # the only words in which a set kept with the runs may differ from the build's
AFTER_A_HALT = "if the run wrote: the board is switched off and on by hand before anything else is done with it (docs/s4_plan.md, section 13, point 7)"


def built_sets() -> list[dict]:
    return [json.loads(s1a_run.STAGES[st.set_name(k)]["expected"].read_text()) for k in range(st.RUNS)]


def kept_name(k: int) -> str:
    return f"expected_{st.set_name(k)}.json"


def sets(root: Path, built: list[dict]) -> tuple[list[dict], list[str]]:
    """The sets the runs under `root` are held to — the ones kept with them; the build's where none is kept — and why
    they cannot be had."""
    kept = [k for k in range(len(built)) if (root / kept_name(k)).exists() or (root / kept_name(k)).is_symlink()]
    if not kept:
        return list(built), ["runs are stored and the sets they were made with are not kept beside them"] if (root / "run00").exists() else []
    if len(kept) != len(built):
        return list(built), [f"{len(kept)} of the {len(built)} sets are kept with the runs, not all"]
    out, problems = [], []
    for k, base in enumerate(built):
        try:
            theirs = json.loads((root / kept_name(k)).read_text())
        except (OSError, ValueError):
            theirs = None
        if not isinstance(theirs, dict) or {n: v for n, v in theirs.items() if n not in IMAGE_WORDS} != {n: v for n, v in base.items() if n not in IMAGE_WORDS}:
            problems.append(f"the set kept with the runs ({kept_name(k)}) is not the set the build writes now, in more than which image it is")
            theirs = base
        out.append(theirs)
    if len({tuple(str(s.get(w)) for w in IMAGE_WORDS) for s in out}) > 1:
        problems.append("the sets kept with the runs do not name one image")
    return out, problems


def read_run(d: Path, k: int, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan of
    run k (`exp`: its set, with the word for COR1). Everything found wanting is listed in "problems"; the run's table is
    kept under "_table"."""
    stage = st.set_name(k)
    out: dict = {"dir": d.name, "run": k, "set": stage, "problems": []}
    bad = out["problems"].append
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError):
        bad("there is no run record"); return out
    if not isinstance(rec, dict):
        bad("the run record is not a record"); return out
    if rec.get("stage") != stage:
        bad(f"the run record is of stage {rec.get('stage')}, not {stage}")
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
    try:
        v = json.loads(json.dumps(s5_4_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), k)))
    except Exception as e:  # noqa: BLE001 — a stored result the judge cannot read through: the chain halts at it and says so, as the run script does of a new one
        bad(f"the judge could not judge the stored result: {type(e).__name__}: {e}"); return out
    out["judge"] = v["verdict"]
    if v["verdict"] != "PASS":
        bad(f"the judge says {v['verdict']}: {v['problems'][:3]}")
    try:
        stored = json.loads((d / "verdict.json").read_text())
    except (OSError, ValueError):
        stored = None
    if stored != v:
        bad("the verdict stored beside the result is not what the judge says of the stored result")
    run, table, bit5 = v.get("run") or {}, v.get("table") or [], v.get("bit_5") or {}
    out.update(sites=run.get("sites"), written=run.get("written"), cells=len(table), cells_that_follow=sum(1 for row in table if row.get("follows")),
               writes=len(v.get("writes") or []), registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               status_bits_other_than_bit_5=sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5}),
               bit_5={"as_said": bit5.get("as_said"), "shown_after": len(bit5.get("shown_after_records") or []), "said_after": len(bit5.get("said_to_show_after_records") or []),
                      "nothing_said_of": len(bit5.get("nothing_said_of_records") or []), "shown_where_nothing_was_said": len(bit5.get("shown_where_nothing_was_said") or []),
                      "shown_where_it_was_said_not_to": bit5.get("shown_where_it_was_said_not_to"), "not_shown_where_it_was_said": bit5.get("not_shown_where_it_was_said"),
                      "still_set_after_clearing": bit5.get("still_set_after_clearing")})
    if v["verdict"] == "PASS":
        if run.get("run") != k:
            bad(f"the result is of run {run.get('run')}: not the run the chain plans here")
        if not table or out["cells_that_follow"] != len(table):
            bad(f"{out['cells_that_follow']} of the run's {len(table)} cells follow")
        if out["status_bits_other_than_bit_5"]:
            bad(f"A PASSING RUN, and bit(s) {out['status_bits_other_than_bit_5']} of the status showed in it: outside the error mask, not in the status of "
                "any clean run so far, and not bit 5 — going on is the owner's to say")
        if not bit5.get("as_said"):
            bad(f"A PASSING RUN, and bit 5 of the status is not as it was said beforehand: shown after record(s) {(bit5.get('shown_where_it_was_said_not_to') or [])[:8]} said "
                f"not to, not shown after {(bit5.get('not_shown_where_it_was_said') or [])[:8]} said to — going on is the owner's to say")
        if bit5.get("nothing_said_of_records"):
            bad(f"A PASSING RUN, and nothing could be said of bit 5 after {len(bit5['nothing_said_of_records'])} of its records: the map of the check bits has no word for a "
                "place of a frame read — going on is the owner's to say")
    out["_table"] = table
    return out


def close(runs: list[dict], known: dict) -> dict:
    """The tables of the runs together: whether they are the cells of the rule, each once, at its place, following."""
    want = [(c["name"], c["position"], c["lut"], c["lut_address"], f"{c['address']:#010x}/{c['word']}/{c['bit']}", c["loaded"])
            for cells in st.cells_of(st.entries_of(known["table"]), st.s5.contents(st.MEMBER)) for c in cells]
    rows = [(row["site"], row["position"], row["lut"], row["lut_address"], row["address"], row["loaded_with"]) for r in runs for row in r["_table"]]
    out = {"cells": len(want), "in_a_table": len(rows), "follow": sum(1 for r in runs for row in r["_table"] if row["follows"]), "sites": len({w[0] for w in want}), "problems": []}
    if sorted(rows) != sorted(want):
        out["problems"].append("the tables of the runs together are not the cells of the rule, each once and at its place")
    if out["follow"] != len(want):
        out["problems"].append(f"{out['follow']} of {len(want)} cells follow")
    return out


def assess(root: Path, built: list[dict], known: dict) -> dict:
    """Where the chain stored under `root` stands: every run in order, each with the decision taken after it, and then
    one of — "go on" (with the next run), "complete", "halted" (with the reasons)."""
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = [p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name)]
    out: dict = {"step": "s5_4", "runs_planned": len(built), "runs": [], "set_aside": [p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name)]}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why), after_a_halt=AFTER_A_HALT); return out

    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > len(built):
        return halted(f"{len(names)} run directories for {len(built)} runs")
    bases, problems = sets(root, built)
    held = declared(root, bases[0])
    if problems or held["problems"]:
        return halted(*problems, *held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    for k, name in enumerate(names):
        r = read_run(root / name, k, s1a_run.with_cor1(st.set_name(k), bases[k], known), known, held)
        out["runs"].append(r)
        first = out["runs"][0]["registers"] if "registers" in out["runs"][0] else {}
        passed = not r["problems"]
        for reg in ("STAT", "COR0"):
            if passed and r["registers"].get(reg) != first.get(reg):
                r["problems"].append(f"A PASSING RUN, and {reg} reads {r['registers'].get(reg)}; in run 0 it read {first.get(reg)} — going on is the owner's to say")
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < len(built) else "complete"
    if len(names) < len(built):
        out.update(state="go on", next_run=len(names))
        return out
    out["closing"] = close(out["runs"], known)
    if out["closing"]["problems"]:
        return halted(*out["closing"]["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment as it is written beside the runs as chain.json: without the tables, which each run's verdict has."""
    return {**a, "runs": [{k: v for k, v in r.items() if k != "_table"} for r in a["runs"]]}


def write_table(a: dict, known: dict) -> dict:
    """What a complete chain found, as it is written out. Half-open (proposal.md, section 3): which site a cell is at is
    what our own design put there."""
    return {"schema": "s5_4_write_table", "schema_version": 1, "label": "half-open", "design": known.get("name"),
            "member": st.MEMBER,
            "what": "bits of configuration memory S5.2 located by reading, each turned over by a write through the configuration port and turned back by a second: the "
                    "design then read the cell of that address of that LUT turned over, and as loaded again. After every write it read the 32 LUTs its word of outputs "
                    "has whole, and the parity over all 512 at every address; around the frames of each state every one of the 32,768 cells; and no other cell read "
                    "otherwise. The first site whole; at each of the 22 others one cell of each of its four LUTs.",
            "not_said": "which pin of a LUT a bit of the address comes in at; anything of the cells that were not turned over, but that they held",
            "counts": {k: a["closing"][k] for k in ("sites", "cells", "follow")},
            "runs": [{"dir": r["dir"], "sites": r["sites"], "result_sha256": r["result_sha256"]} for r in a["runs"]],
            "entries": [dict(row, run=r["dir"]) for r in a["runs"] for row in r["_table"]]}


def drive(root: Path, built: list[dict], known: dict, runner, max_new: int | None = None, say=lambda *_: None, committed=committed, refuses=lambda k, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(k, out)` makes
    run k and leaves its files in the directory `out`. After every run the whole chain is assessed again from what is
    stored. Until a run may be made the chain is "held", which is not a halt; "blocked" beside it says that a run could
    not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(root, built, known)
        if a["state"] == "complete":
            (root / TABLE).write_text(json.dumps(write_table(a, known), indent=1) + "\n")
        elif (root / TABLE).exists():                    # of an earlier look at these runs, which no longer stands
            (root / TABLE).unlink()
            say(f"{TABLE} taken away: the chain is not complete as it is stored now")
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            say(f"{last['dir']}: {', '.join(last.get('sites') or ['?'])}: {last.get('writes', '?')} write(s), {last.get('cells_that_follow', '?')} of {last.get('cells', '?')} cells "
                "follow, bit 5 " + ("as said" if (last.get("bit_5") or {}).get("as_said") else "NOT as said" if "bit_5" in last else "?") + f" — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        k = a["next_run"]
        out = root / f"run{k:02d}"
        why, blocked = "", False
        if a["runs"]:
            why = committed(root / "run00")
            why = why and f"no further run before run 0 is committed as it stands: {why}"
        if not why:
            why = ready(root, sets(root, built)[0][k]) or refuses(k, out)
            why, blocked = why and f"nothing was sent: {why}", bool(why)
        if not why:
            if not a["runs"]:                            # what every run of this chain is made with, kept with them before the first
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
                for n, base in enumerate(built):
                    (root / kept_name(n)).write_text(json.dumps(base, indent=1) + "\n")
            try:
                runner(k, out)
            except RuntimeError as e:                    # the runner could not begin (the board did not come up fresh): nothing was run
                why, blocked = str(e), True
        if why:
            a["held"] = why
            if blocked:
                a["blocked"] = True
            (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
            return a
        out.mkdir(exist_ok=True)                         # a run that left nothing behind is a run directory without a record: a halt
        added += 1


def refusal(k: int, out: Path) -> str:
    """What the run script says if it would refuse run k into this directory, from its own dry run, which sends nothing."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", st.set_name(k), "--out", str(out), "--dry-run"], capture_output=True, text=True)
    return "" if r.returncode == 0 else "the run script refuses the run (" + ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1] + ")"


def board_runner(root: Path):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(k: int, out: Path) -> None:
        came_up_fresh(UB, out.name)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", st.set_name(k), "--go", "--out", str(out)], capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=DIR)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    try:
        built, known = built_sets(), s1a_run.known_for(st.set_name(0))
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the step cannot be had: {e}"); return 2
    if a.go:
        state = drive(a.dir, built, known, board_runner(a.dir), max_new=a.max_new, say=lambda line: print(line, flush=True), refuses=refusal)
    else:
        state = assess(a.dir, built, known)
    print(json.dumps({k: v for k, v in brief(state).items() if k != "runs"}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
