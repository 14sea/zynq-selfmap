#!/usr/bin/env python3
"""S4.4c and S4.4d as chains of their runs — docs/s4_plan.md, sections 49, 50, 59 and 60.

    s4_4c_chain.py --part c --dir DIR [--past runNN ..]                       say where the chain stored in DIR stands; touches no serial port, writes nothing
    s4_4c_chain.py --part c --dir DIR --go [--runs 4,2,3] [--past runNN ..]   go on with it on the board, until every run named is stored, or it is held or halted
    s4_4c_chain.py --part d --dir DIR --c DIR_OF_C [--c-past runNN ..] ..     the same for S4.4d: DIR_OF_C is where the chain of S4.4c is stored

**Which runs are made, and in what order, is the owner's to say** (`--runs`): a part has four runs, one for each
place (host/s4_4c_states.py), and what one run shows may change what is asked of the next (section 59: where another
place of the cell lies in the frames reading C reads, places that follow the write stop the run). Without `--runs`
the chain makes run 1 of S4.4c and no other, and no run of S4.4d.

The runs: DIR/run00, DIR/run01, ... **in the order they were made**; which run of the part each is, its record says
(its set: s4_4c1 .. s4_4c4, s4_4d1 .. s4_4d4). The state of the chain is the stored runs and nothing else. Each is
taken from its files and judged again from its raw words, against the plan of that run, before it is relied on; what
a stored run must show of the image, the design, the lists and the write block it was made with, and of the word it
was given for COR1, is what the chain of S4.3 asks (host/s4_3_chain.py, `bound`, used here and not changed).

**The first run is made alone**, and in S4.4c it is run 1. No further run is started before DIR/run00 is committed
to git as it stands. Until then the chain is "held", which is not a halt. **No run is made twice.**

**In S4.4d no run is made for a place whose run of S4.4c is not stored as one that went through** (section 49): the
runs stored under DIR_OF_C are read as above, each by itself, and those that went through name the places. A run of
S4.4c that went through and that its own chain leaves to the owner (below) names its place only with the owner's
word for it, given here as `--c-past` with its directory under DIR_OF_C. A place whose run of S4.4c stopped at
reading C has no run of S4.4d, and the chain of S4.4d is not kept waiting for one; a place whose run of S4.4c is
not stored, or is left to the owner, is waited for.

Then run after run of those named, as long as each went through and passes. **The chain halts, and going on is the
owner's to say, at a run that**

- **stopped at reading C** and has nothing else wrong — the outcome section 49 names. It is a finding and stays
  where it is; the run is not made again; the board is switched off and on by hand;
- passes or stopped so, and bit 5 of the status did not show after exactly the records it was said to;
- passes or stopped so, and a bit of the status showed that is outside the error mask and in no clean run so far.

The owner's word for going on past such a run is `--past` with its directory, given every time from then on; the
directory must be committed as it stands before a run is made after it.

**Anything else halts it, and nothing is run again**: a run directory that holds neither a run that went through
nor one that stopped at reading C stays where it is until someone has looked and moved it. After a halt in a run
that wrote, the board is switched off and on by hand before anything else is done with it (section 13, point 7):
the chain says so and does nothing about it.

It is complete when every run that is to be made is stored and none is left to the owner: in S4.4c all four; in
S4.4d those whose run of S4.4c went through, once no place is waited for. What each run set down — what the
design read, which bits of the frames were other than the base — is in DIR/chain.json, run by run; the chain adds
nothing to it and takes no outcome for better than another.

Nothing here knows where a place lies, or what an address word means."""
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
import s4_4c_judge  # noqa: E402
import s4_4c_states as stc  # noqa: E402
import status_seen  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, declared, ready  # noqa: E402,F401
from s4_3_chain import AFTER_A_HALT, bound, crc  # noqa: E402,F401

PARTS = {"c": stc.PLACE, "d": stc.SHIFT}
STEP = {stc.PLACE: "s4_4c", stc.SHIFT: "s4_4d"}
ALL = tuple(range(1, stc.RUNS + 1))
FIRST_OF_C = ALL[0]                                       # section 49: run 1 is made alone, stored, committed and read before run 2
WENT, STOPPED = "went through", "stopped at reading C"
OWNERS = "going on past it is the owner's to say (--past {name}); if the run wrote, the board is switched off and on by hand first, and the run is committed as it stands"
NOT_FOR = "no run of S4.4d is made for a place whose run of S4.4c is not stored as one that went through (docs/s4_plan.md, section 49)"
C_STOPPED, C_NONE = "its run of S4.4c stopped at reading C", "no run of S4.4c for its place is stored as one that stands"
C_LEFT = "its run of S4.4c went through and is left to the owner in the chain of S4.4c (--c-past {dir})"
SHOWS = {stc.PLACE: "for each of the four places, what one write of it by PCAP did as far as the run read: what the design read at its 32 outputs and which bits "
                    "of the frames of two columns were other than with the registers all zero, and the same after a second write turned it back — or that "
                    "reading C was not what was sent",
         stc.SHIFT: "for each place a run was made for, what one write of it by PCAP did as far as the run read, and then one shift of zero, and then 32: what "
                    "the design read at its 32 outputs and which bits of the frames of two columns were other than with the registers all zero — or that "
                    "reading C was not what was sent"}


def refusal(kind: str, k: int, out: Path) -> str:
    """What the run script says if it would refuse run k of the part into this directory, from its own dry run."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", stc.set_name(kind, k), "--out", str(out), "--dry-run"],
                       capture_output=True, text=True)
    return "" if r.returncode == 0 else ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1]


def read_run(d: Path, kind: str, sets: dict[int, dict], knowns: dict[int, dict], held: dict) -> dict:
    """One stored run: which run of the part its record says it is, what the run script recorded, and the result judged
    again from its raw words against the plan of that run. What is found wanting is listed in "problems"; what the
    chain halts at and leaves to the owner, in "owners"."""
    out: dict = {"dir": d.name, "run": None, "set": None, "outcome": None, "problems": [], "owners": []}
    bad = out["problems"].append
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError):
        bad("there is no run record"); return out
    if not isinstance(rec, dict):
        bad("the run record is not a record"); return out
    of = {stc.set_name(kind, k): k for k in sets}
    k = of.get(rec.get("stage")) if isinstance(rec.get("stage"), str) else None
    if k is None:
        bad(f"the run record is of stage {rec.get('stage')}: no run of {STEP[kind]}"); return out
    exp, known = sets[k], knowns[k]
    out.update(run=k, set=rec["stage"])
    for p in bound(rec, d, exp, held):
        bad(p)
    if rec.get("restart"):
        bad(f"a reply showed an exception or a restart: {rec['restart']}")
    if not rec.get("went"):
        bad("the prober was not started")
    if rec.get("stop"):
        bad(f"the run script stopped: {rec['stop']}")
    if rec.get("problems"):
        bad(f"the run script found: {rec['problems']}")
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
        v = json.loads(json.dumps(s4_4c_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), kind, k)))
    except Exception as e:  # noqa: BLE001 — a stored result the judge cannot read through: the chain halts at it and says so, as the run script does of a new one
        bad(f"the judge could not judge the stored result: {type(e).__name__}: {e}"); return out
    out["judge"] = v["verdict"]
    if rec.get("verdict") != v["verdict"]:
        bad(f"the run script's verdict is {rec.get('verdict')}; the judge says {v['verdict']} of the stored result")
    try:
        stored = json.loads((d / "verdict.json").read_text())
    except (OSError, ValueError):
        stored = None
    if stored != v:
        bad("the verdict stored beside the result is not what the judge says of the stored result")
    run = v.get("run") or {}
    table = v.get("table") or {}
    bit5 = v.get("bit_5") or {}
    if v["verdict"] == "PASS":
        out["outcome"] = WENT
    elif run.get("a_named_outcome"):
        out["outcome"] = STOPPED
    else:
        bad(f"the judge says {v['verdict']}: {v['problems'][:3]}"); return out
    states = [s.replace(" ", "_") for s in run.get("states") or []]
    out.update(place=run.get("place"), rule=run.get("rule"), cell=table.get("cell"), other_places_of_the_cell=table.get("other_places_of_the_cell"),
               writes=len(v.get("writes") or []), stopped_at_reading_c=run.get("stopped_at_reading_c"),
               set_down={s: table[s] for s in states if s in table} if out["outcome"] == WENT else None,
               registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               bit_5={"as_said": bit5.get("as_said"), "said_after": len(bit5.get("said_to_show_after_records") or []),
                      "shown_after": len(bit5.get("shown_after_records") or []), "shown_where_it_was_said_quiet": bit5.get("shown_where_it_was_said_quiet"),
                      "not_shown_where_it_was_said": bit5.get("not_shown_where_it_was_said"), "nothing_said_of_records": bit5.get("nothing_said_of_records"),
                      "still_set_after_clearing": bit5.get("still_set_after_clearing")})
    # Bits of the status outside the error mask and the word every clean run has had, other than bit 5 (host/status_seen.py):
    # no judge fails a run for one, and none has shown in a run of this stage.
    out["status_bits_other_than_bit_5"] = sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5})
    if out["problems"]:
        return out
    owners = out["owners"].append
    if out["outcome"] == STOPPED:
        owners(v["problems"][0])
    if out["status_bits_other_than_bit_5"]:
        owners(f"bit(s) {out['status_bits_other_than_bit_5']} of the status showed in it: outside the error mask, not in the status of any clean run so far, "
               "and not bit 5 (python3 host/status_seen.py on the run says where)")
    if not bit5.get("as_said"):
        owners(f"bit 5 of the status did not show after exactly the records it was said to: it showed after {out['bit_5']['shown_after']} "
               f"and was said for {out['bit_5']['said_after']} (where said quiet: {(bit5.get('shown_where_it_was_said_quiet') or [])[:8]}; said and not shown: "
               f"{(bit5.get('not_shown_where_it_was_said') or [])[:8]}; nothing said of: {(bit5.get('nothing_said_of_records') or [])[:8]})")
    return out


def run_dirs(root: Path) -> tuple[list[str], str]:
    """The run directories under `root` in their order, or why they are not a chain's: something with the name of a run
    that is no directory, or a gap in the numbers."""
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = sorted(p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name))
    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return names, f"what has the name of a run and is not a directory: {taken}"
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return names, f"the run directories are not run00, run01, ... without a gap: {names}"
    return names, ""


def whole(sets: dict[int, dict], knowns: dict[int, dict]) -> str:
    """Why these are not the sets of a part and what is known for each: "" if there is one of each for each run and all
    declare the same image and the same design."""
    if set(sets) != set(ALL) or set(knowns) != set(ALL):
        return "the part has not a set, and a record of what is known, for each of its runs"
    if any((s.get("image_sha256"), s.get("pl_design")) != (sets[ALL[0]].get("image_sha256"), sets[ALL[0]].get("pl_design")) for s in sets.values()):
        return "the sets of the part do not declare the same image and the same design"
    return ""


def runs_of_c(c_root: Path, sets: dict[int, dict], knowns: dict[int, dict], past: tuple[str, ...] = ()) -> dict[int, dict]:
    """The runs of S4.4c stored under `c_root` that stand — (the run) -> its directory, whether it went through or
    stopped at reading C, and whether its own chain leaves it to the owner without the owner's word (`past`: the
    directories the owner has said to go past). Each is read by itself and judged again. Nothing is said here of a
    run found wanting: the chain of S4.4c says it."""
    names, why = run_dirs(c_root)
    if why or whole(sets, knowns):
        return {}
    held = declared(c_root, sets[ALL[0]])
    if held["problems"]:
        return {}
    out: dict[int, dict] = {}
    for name in names:
        r = read_run(c_root / name, stc.PLACE, sets, knowns, held)
        if not r["problems"]:
            out.setdefault(r["run"], {"dir": name, "outcome": r["outcome"], "left_to_the_owner": bool(r["owners"]) and name not in past})
    return out


def not_for(k: int, c_runs: dict[int, dict], stored: bool = False) -> str:
    """Why no run of S4.4d is made for the place of run k — "" if one may be. `stored`: asked of a run of S4.4d that is
    there already: whether the owner's word was given for its run of S4.4c is then not asked again."""
    c = c_runs.get(k)
    if c is None:
        return C_NONE
    if c["outcome"] != WENT:
        return C_STOPPED
    return C_LEFT.format(dir=c["dir"]) if c["left_to_the_owner"] and not stored else ""


def assess(root: Path, kind: str, sets: dict[int, dict], knowns: dict[int, dict], past: tuple[str, ...] = (), c_runs: dict[int, dict] | None = None) -> dict:
    """Where the chain stored under `root` stands: every run in the order made, each with the decision taken after
    it, and then one of — "go on", "complete", "halted" (with the reasons). `sets`: (the run) -> its set as a run is
    given it; `knowns`: what the judge of each is given; `past`: the directories of runs left to the owner, past which
    the owner has said to go on; `c_runs`, in S4.4d: the runs of S4.4c that stand (`runs_of_c`)."""
    names, why = run_dirs(root)
    there = sorted(root.iterdir()) if root.is_dir() else []
    out: dict = {"step": STEP[kind], "runs_planned": len(ALL), "runs": [], "past": sorted(set(past)),
                 "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}
    if c_runs is not None:
        out["runs_of_s4_4c"] = {str(k): c_runs[k] for k in sorted(c_runs)}

    def halted(*why_: str) -> dict:
        out.update(state="halted", why=list(why_), after_a_halt=AFTER_A_HALT); return out

    if why:
        return halted(why)
    if len(names) > len(ALL):
        return halted(f"{len(names)} run directories for {len(ALL)} runs")
    why = whole(sets, knowns)
    if why:
        return halted(why)
    held = declared(root, sets[ALL[0]])
    if held["problems"]:
        return halted(*held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    seen: dict[int, str] = {}
    left: list[str] = []
    for n, name in enumerate(names):
        r = read_run(root / name, kind, sets, knowns, held)
        out["runs"].append(r)
        k = r["run"]
        if k is not None and not r["problems"]:
            if k in seen:
                r["problems"].append(f"run {k} is stored twice, in {seen[k]} and here: a run is not made again")
            elif kind == stc.PLACE and not seen and k != FIRST_OF_C:
                r["problems"].append(f"the first run of S4.4c is run {FIRST_OF_C} (docs/s4_plan.md, section 49); this is run {k}")
            elif c_runs is not None and not_for(k, c_runs, stored=True):
                r["problems"].append(f"run {k} is stored: {NOT_FOR}: {not_for(k, c_runs, stored=True)}")
            seen.setdefault(k, name)
        if r["problems"]:
            r["decision"] = "halt"
            if names[n + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[n + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        if r["owners"]:
            left.append(name)
            if name not in past:
                r["decision"] = "halt: the owner's to say"
                if names[n + 1:]:
                    r["owners"].append(f"the run directories after it were not looked at: {names[n + 1:]}")
                return halted(*[f"{name}: {p}" for p in r["owners"]], f"{name}: " + OWNERS.format(name=name))
            r["decision"] = "gone past, on the owner's word"
        else:
            r["decision"] = "go on"
    stray = sorted(set(past) - set(left))
    if stray:
        return halted(f"--past names {stray}: the chain holds no run there that is left to the owner")
    # In S4.4d a run that is not stored is one of three: it may be made; it is never made (its run of S4.4c stopped at
    # reading C); or its place is waited for (its run of S4.4c is not stored, or is left to the owner there).
    no_run = {k: not_for(k, c_runs) for k in ALL if k not in seen} if c_runs is not None else {}
    out["runs_not_stored"] = [k for k in ALL if k not in seen and not no_run.get(k)]
    if c_runs is not None:
        out["runs_not_made"] = {str(k): why_ for k, why_ in no_run.items() if why_}
        out["runs_waited_for"] = [k for k, why_ in no_run.items() if why_ and why_ != C_STOPPED]
    if out["runs_not_stored"] or out.get("runs_waited_for"):
        out["state"] = "go on"
        return out
    if out["runs"] and not out["runs"][-1]["owners"]:
        out["runs"][-1]["decision"] = "complete"
    out["closing"] = {"went_through": sorted(r["run"] for r in out["runs"] if r["outcome"] == WENT),
                      "stopped_at_reading_c": sorted(r["run"] for r in out["runs"] if r["outcome"] == STOPPED),
                      "no_run": {str(k): why_ for k, why_ in no_run.items()},
                      "what_it_shows": SHOWS[kind],
                      "what_it_cannot_show": "why a place does what it does; whether the second frame of a stream is written; anything of a frame the run does not "
                                             "read; any place but these four (docs/s4_plan.md, section 49)"}
    out["state"] = "complete"
    return out


def said_of(r: dict) -> str:
    """One line of a stored run, for whoever watches the chain."""
    line = f"{r['dir']}: {r['set']}"
    if r["outcome"] is None:
        return line + f" — {r['decision']}"
    line += f", the place {r.get('place')} ({r.get('rule')}), {r['outcome']}"
    for state, row in (r.get("set_down") or {}).items():
        bits = row.get("how_many_bits_other_than_the_base")
        line += f"; {state}: the design read one at {row.get('outputs_that_read_one')} output(s), {'?' if bits is None else bits} bit(s) of the frames other than the base"
    return line + ", bit 5 " + ("as said" if (r.get("bit_5") or {}).get("as_said") else "NOT as said") + f" — {r['decision']}"


def drive(root: Path, kind: str, sets: dict[int, dict], knowns: dict[int, dict], runner, order: tuple[int, ...] = (), past: tuple[str, ...] = (),
          c_runs: dict[int, dict] | None = None, max_new: int | None = None, say=lambda *_: None, committed=committed, refuses=lambda k, out: "") -> dict:
    """Go on with the chain: the runs of `order` that are not stored, in that order, until one halts it (or `max_new`
    runs have been added). `runner(k, out)` makes run k and leaves its files in the directory `out`. After every run
    the whole chain is assessed again from what is stored. The first run is made alone — in S4.4c it is run 1 — and a
    further run is started only when `committed` finds nothing wanting in its directory, nor in that of any run the
    chain goes past on the owner's word; no run at all unless the image the run script will load is the one the chain
    is made with and `refuses(k, out)` — on the board the run script's own dry run — has nothing to say against it;
    in S4.4d none for a place whose run of S4.4c did not go through. Until then the chain is "held", which is not a
    halt; "blocked" beside it says that a run could not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(root, kind, sets, knowns, past, c_runs)
        (root / "chain.json").write_text(json.dumps(a, indent=1) + "\n")
        if a["runs"]:
            say(said_of(a["runs"][-1]))
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        stored = {r["run"] for r in a["runs"]}
        todo = [k for k in order if k not in stored]
        if not todo:
            a["held"] = (f"every run named is stored; of runs {a['runs_not_stored']}, which is made next is the owner's to say (--runs)" if a["runs_not_stored"] else
                         f"every run that may be made is stored; no run is made for the others: {a['runs_not_made']}")
            (root / "chain.json").write_text(json.dumps(a, indent=1) + "\n")
            return a
        k = todo[0]
        out = root / f"run{len(a['runs']):02d}"
        blocked = True
        if kind == stc.PLACE and not a["runs"] and k != FIRST_OF_C:
            why = f"the first run of S4.4c is run {FIRST_OF_C} (docs/s4_plan.md, section 49), and run {k} was named"
        elif c_runs is not None and not_for(k, c_runs):
            why = f"run {k}: {NOT_FOR}: {not_for(k, c_runs)}"
        else:
            why = ready(root, sets[k]) or refuses(k, out)
        if why:
            why = f"nothing was sent: {why}"
        else:
            for name in (["run00"] if a["runs"] else []) + [p for p in a["past"] if p != "run00"]:
                why, blocked = committed(root / name), False
                if why:
                    why = f"no further run before {name} is committed as it stands: {why}"
                    break
        if not why:
            if not a["runs"] and not (root / KEPT_IMAGE).exists():   # the image every run of this chain is to be made with, kept with them
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
            try:
                runner(k, out)
            except RuntimeError as e:                    # the runner could not begin (the board did not come up fresh): nothing was run
                why, blocked = str(e), True
        if why:
            a["held"] = why
            if blocked:
                a["blocked"] = True
            (root / "chain.json").write_text(json.dumps(a, indent=1) + "\n")
            return a
        out.mkdir(exist_ok=True)                         # a run that left nothing behind is a run directory without a record: a halt
        added += 1


def board_runner(root: Path, kind: str):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(k: int, out: Path) -> None:
        came_up_fresh(UB, out.name)                      # the reset before the run, as S2.2's chain makes it
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", stc.set_name(kind, k), "--go", "--out", str(out)],
                           capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def the_part(kind: str) -> tuple[dict[int, dict], dict[int, dict]]:
    """The sets of a part as a run is given them, and what the judge of each is given — as the run script has them."""
    return ({k: s1a_run.set_of(stc.set_name(kind, k)) for k in ALL}, {k: s1a_run.known_for(stc.set_name(kind, k)) for k in ALL})


def runs_named(text: str) -> tuple[int, ...]:
    """`--runs`: runs of the part, each once, in the order they are to be made."""
    try:
        runs = tuple(int(x) for x in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a list of runs, as 4,2,3")
    if any(k not in ALL for k in runs) or len(set(runs)) != len(runs):
        raise argparse.ArgumentTypeError(f"{text!r}: the runs of a part are {list(ALL)}, and each is made once")
    return runs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=sorted(PARTS), required=True)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--c", type=Path, help="with --part d: where the chain of S4.4c is stored")
    ap.add_argument("--c-past", action="append", default=[], metavar="runNN", help="with --part d: a run of S4.4c that its chain leaves to the owner, taken on the owner's word")
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--runs", type=runs_named, help="the runs to make, in this order, as 4,2,3; without it, run 1 of S4.4c and none of S4.4d")
    ap.add_argument("--past", action="append", default=[], metavar="runNN", help="go on past this stored run, which the chain leaves to the owner")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args(argv)
    kind = PARTS[a.part]
    if (kind == stc.SHIFT) != (a.c is not None) or (a.c_past and kind != stc.SHIFT):
        print("REFUSED: --c names where the chain of S4.4c is stored, and is given with --part d and only with it; so is --c-past"); return 2
    try:
        sets, knowns = the_part(kind)
        c_runs = runs_of_c(a.c, *the_part(stc.PLACE), tuple(a.c_past)) if kind == stc.SHIFT else None
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the part cannot be had: {e}"); return 2
    order = a.runs if a.runs is not None else (FIRST_OF_C,) if kind == stc.PLACE else ()
    if not a.go:
        state = assess(a.dir, kind, sets, knowns, tuple(a.past), c_runs)
    else:
        state = drive(a.dir, kind, sets, knowns, board_runner(a.dir, kind), order, tuple(a.past), c_runs, max_new=a.max_new,
                      say=lambda line: print(line, flush=True),
                      refuses=lambda k, out: (lambda why: f"the run script refuses the run ({why})" if why else "")(refusal(kind, k, out)))
    print(json.dumps({k: v for k, v in state.items() if k != "runs"}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
