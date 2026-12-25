#!/usr/bin/env python3
"""BRAM.12 to BRAM.14, the write side of block RAM, as chains of their runs — docs/bram_plan.md, sections 39 to 41.

    bramw_chain.py 12|13|14                    say where the step's chain stands; touches no serial port, writes nothing
    bramw_chain.py 12|13|14 --go [--max-new N] go on with it on the board, run after run, until it is complete, held or halted
    --dir DIR                                  another directory than the step's own

    step  directory                what it leaves when it is complete
    12    evidence/bram_12_17A6    sent_back.json: the frames sent back as they were read, each as it was
    13    evidence/bram_13_17A6    cells.json: the cells turned over and back, and whether the second frame of a stream is written
    14    evidence/bram_14_17A6    write_table.json: the sample — cells of every memory, each turned over and back

The state of a chain is its stored runs and nothing else. Each run is taken from its files and judged again from its
raw words (host/bramw_judge.py), against the plan of that run, before it is relied on; what its record must show —
the image, the design, the three lists, the word for COR1 — is what the chain of S4.3 asks.

**A step is run only when the step before it is complete when taken again, its product the file its runs give, and
its directory in git as it stands**; only over a read side that is in git as it stands: the table of BRAM.7 and the
stored runs the frames are held to; and only when what is said beforehand (host/bramw_predict.py) is stored, in git
as it stands, and what that program gives now.

**Run 0 of a step is made alone.** No further run of the step is started before its run00 is committed to git as it
stands; until then the chain is "held", which is not a halt.

Then run after run, as long as each went through, passes, has every line of its table holding, showed no bit of the
status that no clean run has shown, showed bit 5 after every record it was said for and after no other (a record of
which nothing can be said halts it too), and read STAT and COR0 as the step's run 0 did. A run in which one of the
last three is otherwise is a passing run, and the chain halts at it: going on is the owner's to say.

**Anything else halts it, and nothing is run again** — a cell that does not keep its write among it: that is a
result, and it is the owner's to say what follows. A run directory that does not hold a passing run stays where it
is until someone has looked and moved it. After a halt in a run that wrote, the board is switched off and on by hand
before anything else is done with it: the chain says so and does nothing about it.

The sets are kept with the runs, with the image, before the first is made, and the runs are held to these from then on."""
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
import bramw_judge  # noqa: E402
import bramw_predict  # noqa: E402
import bramw_states as st  # noqa: E402
import s1a_run  # noqa: E402
import status_seen  # noqa: E402
from bramb_chain import committed  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, crc, declared, ready  # noqa: E402
from s4_3_chain import bound  # noqa: E402

ORDER = st.STEPS
DIRS = {step: ROOT / "evidence" / f"bram_{step}_17A6" for step in ORDER}
PRODUCT = {12: "sent_back.json", 13: "cells.json", 14: "write_table.json"}
IMAGE_WORDS = ("image_sha256", "image_crc32", "image_bytes")     # the only words in which a set kept with the runs may differ from the build's
AFTER_A_HALT = "if the run wrote: the board is switched off and on by hand before anything else is done with it (docs/s4_plan.md, section 13, point 7)"
# what a run is made over, which the chain did not make: in git as it stands before anything is sent
READ_SIDE = {step: (st.TABLE, st.TABLE.parent / "table.bin", bramw_judge.BASES[st.CONTENT[step]][0]) for step in ORDER}


def built_sets(step: int) -> list[dict]:
    return [json.loads(s1a_run.STAGES[st.set_name(step, k)]["expected"].read_text()) for k in range(st.RUNS[step])]


def kept_name(step: int, k: int) -> str:
    return f"expected_{st.set_name(step, k)}.json"


def sets(step: int, root: Path, built: list[dict]) -> tuple[list[dict], list[str]]:
    """The sets the runs under `root` are held to — the ones kept with them; the build's where none is kept — and why
    they cannot be had."""
    kept = [k for k in range(len(built)) if (root / kept_name(step, k)).exists() or (root / kept_name(step, k)).is_symlink()]
    if not kept:
        return list(built), ["runs are stored and the sets they were made with are not kept beside them"] if (root / "run00").exists() else []
    if len(kept) != len(built):
        return list(built), [f"{len(kept)} of the {len(built)} sets are kept with the runs, not all"]
    out, problems = [], []
    for k, base in enumerate(built):
        try:
            theirs = json.loads((root / kept_name(step, k)).read_text())
        except (OSError, ValueError):
            theirs = None
        if not isinstance(theirs, dict) or {n: v for n, v in theirs.items() if n not in IMAGE_WORDS} != {n: v for n, v in base.items() if n not in IMAGE_WORDS}:
            problems.append(f"the set kept with the runs ({kept_name(step, k)}) is not the set the build writes now, in more than which image it is")
            theirs = base
        out.append(theirs)
    if len({tuple(str(s.get(w)) for w in IMAGE_WORDS) for s in out}) > 1:
        problems.append("the sets kept with the runs do not name one image")
    return out, problems


def read_run(d: Path, step: int, k: int, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan of
    run k of the step (`exp`: its set, with the word for COR1). Everything found wanting is listed in "problems"; the
    run's table is kept under "_table"."""
    stage = st.set_name(step, k)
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
        v = json.loads(json.dumps(bramw_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), step, k)))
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
    run, table, bit5, pl = v.get("run") or {}, v.get("table") or [], v.get("bit_5") or {}, v.get("pl") or {}
    out.update(written=run.get("written"), lines=len(table), lines_that_hold=sum(1 for row in table if row.get("as_it_was" if step == 12 else "follows")),
               writes=len(v.get("writes") or []), registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               die=pl.get("die"), an_output_moved_in=pl.get("an_output_moved_in"), the_second_frame_of_a_stream=run.get("the_second_frame_of_a_stream"),
               status_bits_other_than_bit_5=sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5}),
               bit_5={"as_said": bit5.get("as_said"), "shown_after": len(bit5.get("shown_after_records") or []), "said_after": len(bit5.get("said_to_show_after_records") or []),
                      "nothing_said_of": len(bit5.get("nothing_said_of_records") or []), "shown_where_nothing_was_said": len(bit5.get("shown_where_nothing_was_said") or []),
                      "shown_where_it_was_said_not_to": bit5.get("shown_where_it_was_said_not_to"), "not_shown_where_it_was_said": bit5.get("not_shown_where_it_was_said"),
                      "still_set_after_clearing": bit5.get("still_set_after_clearing")})
    if v["verdict"] == "PASS":
        if (run.get("step"), run.get("run")) != (f"BRAM.{step}", k):
            bad(f"the result is of run {run.get('run')} of {run.get('step')}: not the run the chain plans here")
        if not table or out["lines_that_hold"] != len(table):
            bad(f"{out['lines_that_hold']} of the {len(table)} lines of the run's table hold")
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


def line_of(cell: dict) -> tuple:
    return (cell["name"], cell["index"], cell["bit_of_word"], f"{cell['address']:#010x}/{cell['word']}/{cell['bit']}", cell["loaded"])


def close(step: int, runs: list[dict], known: dict) -> dict:
    """The tables of the runs together: whether they are the lines of the rule, each once, at its place, holding."""
    planned = [st.cells_of(step, k, known, known["census"], known["table"]) for k in range(st.runs_of(step, known))]
    out: dict = {"problems": []}
    if step == 12:
        want = [f"{far:#010x}" for _, fars in planned for far in fars]
        rows = [row["frame"] for r in runs for row in r["_table"]]
        held = sum(1 for r in runs for row in r["_table"] if row["as_it_was"])
        out.update(frames=len(want), in_a_table=len(rows), as_they_were=held)
    else:
        want = [line_of(c) for cells, _ in planned for c in cells]
        rows = [(row["name"], row["index"], row["bit_of_word"], row["address"], row["holds"]) for r in runs for row in r["_table"]]
        held = sum(1 for r in runs for row in r["_table"] if row["follows"])
        out.update(cells=len(want), in_a_table=len(rows), follow=held, memories=len({w[0] for w in want}),
                   parity_cells=sum(1 for cells, _ in planned for c in cells if c["parity"]), cells_that_hold_one=sum(w[4] for w in want))
        if step == 13:
            out["the_second_frame_of_a_stream"] = runs[st.SECOND]["the_second_frame_of_a_stream"] if len(runs) > st.SECOND else None
            if out["the_second_frame_of_a_stream"] not in (bramw_judge.WRITTEN, bramw_judge.NOT_WRITTEN):
                out["problems"].append("the run on the second frame gave no answer")
    if sorted(rows) != sorted(want) or len(set(want)) != len(want):
        out["problems"].append("the tables of the runs together are not the lines of the rule, each once and at its place")
    if held != len(want):
        out["problems"].append(f"{held} of {len(want)} lines hold")
    return out


def assess(step: int, root: Path, built: list[dict], known: dict) -> dict:
    """Where the chain stored under `root` stands: every run in order, each with the decision taken after it, and then
    one of — "go on" (with the next run), "complete", "halted" (with the reasons)."""
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = [p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name)]
    out: dict = {"step": f"bram_{step}", "runs_planned": len(built), "runs": [], "set_aside": [p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name)]}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why), after_a_halt=AFTER_A_HALT); return out

    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > len(built):
        return halted(f"{len(names)} run directories for {len(built)} runs")
    bases, problems = sets(step, root, built)
    held = declared(root, bases[0])
    if problems or held["problems"]:
        return halted(*problems, *held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    for k, name in enumerate(names):
        r = read_run(root / name, step, k, s1a_run.with_cor1(st.set_name(step, k), bases[k], known), known, held)
        out["runs"].append(r)
        first = out["runs"][0]["registers"] if "registers" in out["runs"][0] else {}
        passed = not r["problems"]
        for reg in ("STAT", "COR0"):
            if passed and r["registers"].get(reg) != first.get(reg):
                r["problems"].append(f"A PASSING RUN, and {reg} reads {r['registers'].get(reg)}; in run 0 it read {first.get(reg)} — going on is the owner's to say")
        of_the_table = (known.get("as_stored") or {}).get("die")       # the table and the frames a write goes by are one die's
        if passed and r.get("die") != of_the_table:
            r["problems"].append(f"A PASSING RUN, and the die's number reads {r.get('die')}; the stored runs of the read side, whose table and frames this step goes by, "
                                 f"name {of_the_table} — going on is the owner's to say")
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < len(built) else "complete"
    if len(names) < len(built):
        out.update(state="go on", next_run=len(names))
        return out
    out["closing"] = close(step, out["runs"], known)
    if out["closing"]["problems"]:
        return halted(*out["closing"]["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment as it is written beside the runs as chain.json: without the tables, which each run's verdict has."""
    return {**a, "runs": [{k: v for k, v in r.items() if k != "_table"} for r in a["runs"]]}


WHAT = {12: "frames of block type 1, each sent back through the configuration port as it was read a moment before, with the frame after it: the three readings of both frames "
            "around the write were alike and what the read side stored, every frame the run read was afterwards what it was before, and the design's check of every word "
            "of every memory found none changed",
        13: "bits of configuration memory that BRAM.7 located by reading as cells of block RAMs, each turned over by a write through the configuration port and turned back by "
            "a second: the design then read that bit of that word of that memory turned over, and as it was again, through port A and, where port B shows the cell, through "
            "port B; after every write its check of every word of every memory found that word unlike the content and no other. In one run the clock of the memories was "
            "stopped while each write was made. In another the cell lay in the second frame of the stream: `the_second_frame_of_a_stream` says whether that frame is written",
        14: "the sample: of every memory of the design one word of one frame, and in it up to four cells — data and parity, holding zero and one — each turned over by a "
            "write through the configuration port and turned back by a second, the memories holding the content w19: the design then read that bit of that word turned "
            "over, and as it was again; after every write its check of every word of every memory found that word unlike the content and no other"}
NOT_SAID = ("anything of a cell that was not turned over, but that the design's check found it as the content has it; anything of the ten places of a frame that read one, of "
            "the word with the check bits, or of the columns of block type 1 without cells: no write was sent there; what a frame the run did not read holds")


def product(step: int, a: dict, known: dict) -> dict:
    """What a complete chain found, as it is written out. Half-open (proposal.md, section 3): which memory a cell is of
    is what our own design put there."""
    return {"schema": {12: "bram_12_sent_back", 13: "bram_13_cells", 14: "bram_14_write_table"}[step], "schema_version": 1, "label": "half-open", "design": known.get("name"),
            "content": st.CONTENT[step], "what": WHAT[step], "not_said": NOT_SAID, "counts": {k: v for k, v in a["closing"].items() if k != "problems"},
            "runs": [{"dir": r["dir"], "set": r["set"], "written": r["written"], "result_sha256": r["result_sha256"]} for r in a["runs"]],
            "entries": [dict(row, run=r["dir"]) for r in a["runs"] for row in r["_table"]]}


def stands(step: int, root: Path, a: dict, known: dict, committed=committed) -> str:
    """Why the next step may not be run on what is stored of this one, or "": complete when taken again, its product
    the file its runs give, and the directory in git as it stands."""
    if a["state"] != "complete":
        return f"BRAM.{step} is {a['state']}, not complete, when its stored runs are taken again" + (f": {a['why'][0]}" if a.get("why") else "")
    try:
        stored = json.loads((root / PRODUCT[step]).read_text())
    except (OSError, ValueError):
        return f"{PRODUCT[step]} of BRAM.{step} is not there as a file that can be read"
    if stored != json.loads(json.dumps(product(step, a, known))):
        return f"{PRODUCT[step]} of BRAM.{step} is not what its stored runs give when they are taken again"
    return committed(root)


def read_side_stands(step: int, committed=committed) -> str:
    """Why no run of the step may be sent over the read side as it lies there, or "": the table of BRAM.7 and the stored
    runs the frames are held to, each in git as it stands."""
    for path in READ_SIDE[step]:
        why = committed(path)
        if why:
            return f"the read side is not in git as it stands ({s1a_run.named(path)}): {why}"
    return ""


def prediction_stands(committed=committed, path: Path = bramw_predict.STORED, now=bramw_predict.now) -> str:
    """Why no run may be sent with what is said beforehand as it lies there, or "": stored, what the program gives now,
    and in git as it stands."""
    try:
        stored = json.loads(path.read_text())
    except (OSError, ValueError):
        return f"what is said beforehand is not stored as a file that can be read ({s1a_run.named(path)})"
    if stored != json.loads(json.dumps(now())):
        return f"what is said beforehand ({s1a_run.named(path)}) is not what host/bramw_predict.py gives now"
    why = committed(path)
    return why and f"what is said beforehand is not in git as it stands ({s1a_run.named(path)}): {why}"


def up_to(step: int, dirs: dict[int, Path], committed=committed) -> str:
    """Why the steps before this one do not stand, each taken again from what is stored; "" if they do."""
    for s in ORDER[:ORDER.index(step)]:
        known = s1a_run.known_for(st.set_name(s, 0))
        why = stands(s, dirs[s], assess(s, dirs[s], built_sets(s), known), known, committed)
        if why:
            return why
    return ""


def drive(step: int, root: Path, built: list[dict], known: dict, runner, before_stands: str = "", max_new: int | None = None, say=lambda *_: None, committed=committed,
          refuses=lambda k, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(k, out)` makes
    run k and leaves its files in the directory `out`. After every run the whole chain is assessed again from what is
    stored. Until a run may be made the chain is "held", which is not a halt; "blocked" beside it says that a run could
    not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(step, root, built, known)
        if a["state"] == "complete":
            (root / PRODUCT[step]).write_text(json.dumps(product(step, a, known), indent=1) + "\n")
        elif (root / PRODUCT[step]).exists():            # of an earlier look at these runs, which no longer stands
            (root / PRODUCT[step]).unlink()
            say(f"{PRODUCT[step]} taken away: the chain is not complete as it is stored now")
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            say(f"{last['dir']}: {last.get('writes', '?')} write(s), {last.get('lines_that_hold', '?')} of {last.get('lines', '?')} lines hold, bit 5 "
                + ("as said" if (last.get("bit_5") or {}).get("as_said") else "NOT as said" if "bit_5" in last else "?")
                + (f", the second frame of a stream: {last['the_second_frame_of_a_stream']}" if last.get("the_second_frame_of_a_stream") else "") + f" — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        k = a["next_run"]
        out = root / f"run{k:02d}"
        blocked = False
        why = f"no run of BRAM.{step}: {before_stands}" if before_stands else ""
        if not why and a["runs"]:
            why = committed(root / "run00")
            why = why and f"no further run before run 0 is committed as it stands: {why}"
        if not why:
            why = ready(root, sets(step, root, built)[0][k]) or refuses(k, out)
            why, blocked = why and f"nothing was sent: {why}", bool(why)
        if not why:
            if not a["runs"]:                            # what every run of this chain is made with, kept with them before the first
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
                for n, base in enumerate(built):
                    (root / kept_name(step, n)).write_text(json.dumps(base, indent=1) + "\n")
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


def arguments(step: int, k: int, out: Path) -> list[str]:
    return ["--stage", st.set_name(step, k), "--out", str(out)]


def refusal(step: int, k: int, out: Path) -> str:
    """What the run script says if it would refuse run k into this directory, from its own dry run, which sends nothing."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *arguments(step, k, out), "--dry-run"], capture_output=True, text=True)
    return "" if r.returncode == 0 else "the run script refuses the run (" + ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1] + ")"


def board_runner(step: int, root: Path):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(k: int, out: Path) -> None:
        came_up_fresh(UB, out.name)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *arguments(step, k, out), "--go"], capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=[str(s) for s in ORDER])
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    step = int(a.step)
    root = a.dir or DIRS[step]
    try:
        built, known = built_sets(step), s1a_run.known_for(st.set_name(step, 0))
        s1a_run.with_cor1(st.set_name(step, 0), built[0], known)        # what every run's set is given: asked here, where it can be refused in words
        why = (read_side_stands(step, committed) or prediction_stands(committed) or up_to(step, DIRS, committed)) if a.go else ""   # looking asks git nothing
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the step cannot be had: {e}"); return 2
    if not a.go:
        state = assess(step, root, built, known)
    elif why:
        print(f"HELD: no run of BRAM.{step}: {why}")
        return 1
    else:
        state = drive(step, root, built, known, board_runner(step, root), max_new=a.max_new, say=lambda line: print(line, flush=True), committed=committed,
                      refuses=lambda k, out: refusal(step, k, out))
    print(json.dumps({k: v for k, v in brief(state).items() if k not in ("runs", "made_with")}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
