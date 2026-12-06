#!/usr/bin/env python3
"""S4.3: a part as a chain of its runs — docs/s4_plan.md, sections 31 and 32.

    s4_3_chain.py --dir DIR --part up|down                      say where the chain stored in DIR stands; touches no serial port, writes nothing
    s4_3_chain.py --dir DIR --part up|down --go [--max-new N]   go on with it on the board, run after run, until it is complete, held or halted
        --edge                the runs whose frame is the last of its column are made too (the owner's word for them)
        --part-1 DIR1         for the part `down`: where part 1 is stored; no run of part 2 is made unless that chain is complete

The runs: DIR/run00, DIR/run01, ... are the runs of the part in the rule's order (host/s4_3_states.py): run k is the
set s4_3u<k> or s4_3d<k>. The state of the chain is the stored runs and nothing else. Each run is taken from its files
and judged again from its raw words, against the plan of that run, before it is relied on; what a stored run must
show of the image, the design and the lists it was made with is what the chain of S2.3 asks, and the write block the
same way, and the word it was given for COR1.

**Run 0 is made alone.** No further run is started before DIR/run00 is committed to git as it stands. Until then the
chain is "held", which is not a halt.

Then run after run, as long as each went through, passes, has every cell of its table following, and **showed bit 5
of the status after exactly the records it was said to** (section 31, outcome 10). A run in which bit 5 showed
otherwise is a passing run, and the chain halts at it: going on is the owner's to say.

**The runs at the edge of a column** — where the address after the frame written lies in another column, so that the
second frame of the write is a frame in which S2 found no cell — are made only when the chain is told to (--edge).
Without it the chain is held before the first of them.

**Anything else halts it, and nothing is run again**: a run directory that does not hold a passing run stays where it
is until someone has looked and moved it. After a halt in a run that wrote, the board is switched off and on by hand
before anything else is done with it (section 13, point 7): the chain says so and does nothing about it.

It is complete when every run is stored and the tables together are the part: every cell of S2.3's map in exactly one
run's table, at the map's place, following. Then the description is written (DIR/write_map.json,
schemas/write_map_v1.schema.json).

Nothing here knows where a cell lies, or what an address word means."""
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
import s2_3_chain  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_3_judge  # noqa: E402
import s4_3_states as st3  # noqa: E402
import s4_3_table  # noqa: E402
import status_seen  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, crc, declared, ready  # noqa: E402,F401

MAP = "write_map.json"
AFTER_A_HALT = ("if the run wrote: the board is switched off and on by hand before anything else is done with it (docs/s4_plan.md, section 13, point 7)")


def bound(rec: dict, d: Path, exp: dict, held: dict) -> list[str]:
    """Why a run's record does not show the run to have been made with what the set declares: what the chain of S2.3
    asks — the image, the design, the list of reads, the list of accesses — and the write block the same way, and the
    word for COR1."""
    problems = s2_3_chain.bound(rec, d, exp, held)
    if problems == ["the run record has no list of steps"] or (problems and problems[0].startswith("the run record does not show one load")):
        return problems
    steps = rec["steps"]
    cmds = [s.get("cmd") if isinstance(s.get("cmd"), str) else "" for s in steps]
    at_start = cmds.index(f"go {s1a_run.IMG_ADDR:08x}")
    planned = s1a_run.wblk_bytes(exp)
    cmd = f"crc32 {s1a_run.WBLK_ADDR:08x} {len(planned):x}"
    said = [x for x in (s1a_run.whole(cmd, s.get("reply") if isinstance(s.get("reply"), str) else "") for s in steps if s.get("cmd") == cmd) if x is not None]
    before = [x for x in (s1a_run.whole(cmd, s.get("reply") if isinstance(s.get("reply"), str) else "") for s in steps[:at_start] if s.get("cmd") == cmd)
              if x is not None]
    if not before or set(said) != {crc(planned)}:
        problems.append(f"the run record does not show the write block planned for the run (crc32 {crc(planned)}) in RAM before the start: {said}")
    try:
        kept = (d / "wblk.bin").read_bytes()
    except OSError:
        kept = None
    if kept != planned:
        problems.append("the write block kept beside the run is not the block planned for it" if kept is not None else "no write block is kept beside the run")
    cor1 = rec.get("cor1") if isinstance(rec.get("cor1"), dict) else {}
    if cor1.get("word") != exp["params"][s1a_run.P_COR1]:
        problems.append(f"the run record says the run was given {cor1.get('word')} for COR1; the set in force has {exp['params'][s1a_run.P_COR1]}")
    return problems


def refusal(kind: str, k: int, out: Path) -> str:
    """What the run script says if it would refuse run k of the part into this directory, from its own dry run."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", st3.set_name(kind, k), "--out", str(out), "--dry-run"],
                       capture_output=True, text=True)
    return "" if r.returncode == 0 else ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1]


def read_run(d: Path, kind: str, k: int, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan of
    run k of the part (`exp`: its set, with the word for COR1). Everything found wanting is listed in "problems"; the
    run's table is kept under "_table" for what is made of it afterwards."""
    stage = st3.set_name(kind, k)
    out: dict = {"dir": d.name, "kind": kind, "run": k, "set": stage, "problems": []}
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
        v = json.loads(json.dumps(s4_3_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), kind, k)))
    except Exception as e:  # noqa: BLE001 — a stored result the judge cannot read through: the chain halts at it and says so, as the run script does of a new one
        bad(f"the judge could not judge the stored result: {type(e).__name__}: {e}"); return out
    out["judge"] = v["verdict"]
    # Bits of the status outside the error mask and the word every clean run has had, other than bit 5 (host/status_seen.py):
    # no judge fails a run for one, and none has shown in a run of this stage.
    out["status_bits_other_than_bit_5"] = sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5})
    if v["verdict"] != "PASS":
        bad(f"the judge says {v['verdict']}: {v['problems'][:3]}")
    try:
        stored = json.loads((d / "verdict.json").read_text())
    except (OSError, ValueError):
        stored = None
    if stored != v:
        bad("the verdict stored beside the result is not what the judge says of the stored result")
    run = v.get("run") or {}
    table = v.get("table") or []
    bit5 = v.get("bit_5") or {}
    out.update(address=run.get("address"), word=run.get("word"), address_after=run.get("address_after"),
               at_the_edge_of_its_column=run.get("the_address_after_is_in_another_column"),
               cells=len(table), cells_that_follow=sum(1 for row in table if row.get("follows")), writes=len(v.get("writes") or []),
               registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               bit_5={"as_said": bit5.get("as_said"), "said_after": len(bit5.get("said_to_show_after_records") or []),
                      "shown_after": len(bit5.get("shown_after_records") or []), "shown_where_it_was_not_said": bit5.get("shown_where_it_was_not_said"),
                      "not_shown_where_it_was_said": bit5.get("not_shown_where_it_was_said"),
                      "still_set_after_clearing": bit5.get("still_set_after_clearing")})
    if v["verdict"] == "PASS":
        if (run.get("kind"), run.get("run")) != (kind, k):
            bad(f"the result is of run {run.get('run')} of the part {run.get('kind')}: not the run the chain plans here")
        if not table or out["cells_that_follow"] != len(table):
            bad(f"{out['cells_that_follow']} of the run's {len(table)} cells follow")
        if out["status_bits_other_than_bit_5"]:
            bad(f"A PASSING RUN, and bit(s) {out['status_bits_other_than_bit_5']} of the status showed in it: outside the error mask, not in the status of "
                "any clean run so far, and not bit 5 (python3 host/status_seen.py on the run says where) — going on is the owner's to say")
        if not bit5.get("as_said"):
            bad(f"A PASSING RUN, and bit 5 of the status did not show after exactly the records it was said to: it showed after {out['bit_5']['shown_after']} "
                f"and was said for {out['bit_5']['said_after']} (where not said: {(bit5.get('shown_where_it_was_not_said') or [])[:8]}; said and not shown: "
                f"{(bit5.get('not_shown_where_it_was_said') or [])[:8]}) — the chain does not go on; going on is the owner's to say")
    out["_table"] = table
    return out


def assess(root: Path, kind: str, sets: list[dict], knowns: list[dict]) -> dict:
    """Where the chain stored under `root` stands: every run in order, each with the decision taken after it, and then
    one of — "go on" (with the next run), "complete", "halted" (with the reasons). `sets`: the part's sets in the
    order of its runs, each as a run is given it; `knowns`: what the judge of each is given."""
    runs = len(sets)
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = sorted(p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name))
    out: dict = {"step": "s4_3", "part": kind, "runs_planned": runs, "runs": [],
                 "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why), after_a_halt=AFTER_A_HALT); return out

    if kind not in st3.PARTS:
        return halted(f"S4.3 has no part {kind!r}")
    if root.is_dir() and (root / MAP).exists():
        out["write_map_file"] = "there"                  # the driver writes it when the chain is complete and takes it away when it is not
    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > runs:
        return halted(f"{len(names)} run directories for {runs} runs")
    if not sets or len(knowns) != runs:
        return halted("the part has no sets, or not one record of what is known for each")
    if any((s.get("image_sha256"), s.get("pl_design")) != (sets[0].get("image_sha256"), sets[0].get("pl_design")) for s in sets):
        return halted("the sets of the part do not declare the same image and the same design")
    held = declared(root, sets[0])
    if held["problems"]:
        return halted(*held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    try:
        edge = [r["column_after"] is not None for r in st3.runs(knowns[0]["census"], knowns[0]["ram_map"])]
    except (ValueError, KeyError, TypeError, StopIteration) as e:
        return halted(f"the runs of the part cannot be made from what is known: {type(e).__name__}: {e}")
    if len(edge) != runs:
        return halted(f"the stored map gives {len(edge)} runs a part; {runs} sets were given")
    out["runs_at_the_edge_of_a_column"] = [k for k, at in enumerate(edge) if at]
    for k, name in enumerate(names):
        r = read_run(root / name, kind, k, sets[k], knowns[k], held)
        out["runs"].append(r)
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < runs else "complete"
    if len(names) < runs:
        out.update(state="go on", next_run=len(names), next_run_is_at_the_edge_of_a_column=edge[len(names)])
        return out
    closing = s4_3_table.close([{"dir": r["dir"], "run": r["run"], "table": r["_table"]} for r in out["runs"]], knowns[0]["ram_map"])
    out["closing"] = {key: val for key, val in closing.items() if key != "rows"}
    out["_closing"] = closing
    if closing["problems"]:
        return halted(*closing["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment as it is written beside the runs as chain.json: without the tables, which each run's verdict has."""
    b = {k: v for k, v in a.items() if k != "_closing"}
    b["runs"] = [{k: v for k, v in r.items() if k != "_table"} for r in a["runs"]]
    return b


def write_map_file(a: dict, kind: str, knowns: list[dict], map_name: str) -> dict:
    """What a complete chain found, as it is written out."""
    runs = [{"dir": r["dir"], "run": r["run"], "table": r["_table"], "result_sha256": r["result_sha256"], "address": r["address"], "word": r["word"]}
            for r in a["runs"]]
    return s4_3_table.write_map(knowns[0], kind, runs, knowns[0]["ram_map"], a["_closing"], map_name)


def drive(root: Path, kind: str, sets: list[dict], knowns: list[dict], runner, max_new: int | None = None, say=lambda *_: None, committed=committed,
          refuses=lambda k, out: "", edge: bool = False, part_1=lambda: "", map_name: str = "S2.3's stored map") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(k, out)` makes
    run k and leaves its files in the directory `out`. After every run the whole chain is assessed again from what is
    stored. Run 0 is made alone: a further run is started only when `committed` finds nothing wanting in run 0's
    directory; a run at the edge of a column only when `edge` is given; no run at all unless the image the run script
    will load is the one the chain is made with, `refuses(k, out)` — on the board the run script's own dry run — has
    nothing to say against it, and `part_1()` — for part 2, whether part 1 is complete — has nothing either. Until
    then the chain is "held", which is not a halt; "blocked" beside it says that a run could not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(root, kind, sets, knowns)
        if a["state"] == "complete":
            (root / MAP).write_text(json.dumps(write_map_file(a, kind, knowns, map_name), indent=1) + "\n")
            a["write_map_file"] = "there"
        elif a.pop("write_map_file", None):              # of an earlier look at these runs, which no longer stands
            (root / MAP).unlink()
            say(f"{MAP} taken away: the chain is not complete as it is stored now")
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            say(f"{last['dir']}: {last['set']}, {last.get('address')} word {last.get('word')}, {last.get('writes', '?')} write(s), "
                f"{last.get('cells_that_follow', '?')} of {last.get('cells', '?')} cells follow, bit 5 "
                + ("as said" if (last.get("bit_5") or {}).get("as_said") else "NOT as said" if "bit_5" in last else "?") + f" — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        k = a["next_run"]
        out = root / f"run{k:02d}"
        why, blocked = ready(root, sets[k]) or part_1() or refuses(k, out), True
        if why:
            why = f"nothing was sent: {why}"
        elif a["runs"]:
            why, blocked = committed(root / "run00"), False
            if why:
                why = f"no further run before run 0 is committed as it stands: {why}"
        if not why and a["next_run_is_at_the_edge_of_a_column"] and not edge:
            why, blocked = (f"run {k} writes the last frame of its column — the second frame of its writes is a frame of the column after — and the chain "
                            "was not told to make it (--edge): that is the owner's word"), False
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
            (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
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
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", st3.set_name(kind, k), "--go", "--out", str(out)],
                           capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def the_part(kind: str) -> tuple[list[dict], list[dict]]:
    """The sets of a part as a run is given them, and what the judge of each is given — as the run script has them."""
    names = [st3.set_name(kind, k) for k in range(s4_3_judge.RUNS)]
    return [s1a_run.set_of(name) for name in names], [s1a_run.known_for(name) for name in names]


def part_1_stands(directory: Path | None) -> str:
    """For part 2: why no run of it is made — "" if the chain of part 1 stored in `directory` is complete."""
    if directory is None:
        return "part 2 is made when part 1 is complete, and it was not said where part 1 is stored (--part-1)"
    try:
        a = assess(directory, st.UP, *the_part(st.UP))
    except (OSError, ValueError) as e:
        return f"part 2 is made when part 1 is complete, and the chain stored in {s4_3_judge.named(directory.resolve())} cannot be read: {e}"
    return "" if a["state"] == "complete" else (f"part 2 is made when part 1 is complete; the chain stored in {s4_3_judge.named(directory.resolve())} "
                                                f"is: {a['state']}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--part", choices=st3.PARTS, required=True)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    ap.add_argument("--edge", action="store_true", help="make the runs whose frame is the last of its column too")
    ap.add_argument("--part-1", type=Path, help="for the part `down`: where the chain of part 1 is stored")
    a = ap.parse_args()
    if a.part_1 is not None and a.part != st.DOWN:
        print("REFUSED: --part-1 says where part 1 is stored, for the part `down`; the part `up` is part 1"); return 2
    try:
        sets, knowns = the_part(a.part)
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the part cannot be had: {e}"); return 2
    if not a.go:
        state = assess(a.dir, a.part, sets, knowns)
    else:
        state = drive(a.dir, a.part, sets, knowns, board_runner(a.dir, a.part), max_new=a.max_new, say=lambda line: print(line, flush=True),
                      refuses=lambda k, out: (lambda why: f"the run script refuses the run ({why})" if why else "")(refusal(a.part, k, out)),
                      edge=a.edge, part_1=(lambda: part_1_stands(a.part_1)) if a.part == st.DOWN else (lambda: ""), map_name=s4_3_judge.named(st.RAM_MAP))
    print(json.dumps({k: v for k, v in brief(state).items() if k != "runs"}, indent=1))
    if state["state"] != "complete" and state.get("write_map_file"):
        print(f"NOTE: a {MAP} lies beside these runs, and the chain is not complete as it is stored now: it does not stand")
    if state.get("held"):
        print(f"HELD: {state['held']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
