#!/usr/bin/env python3
"""S4.4a: the pass as a chain of its runs — docs/s4_plan.md, sections 49 and 50.

    s4_4_chain.py --dir DIR                      say where the chain stored in DIR stands; touches no serial port, writes nothing
    s4_4_chain.py --dir DIR --go [--max-new N]   go on with it on the board, run after run, until it is complete, held or halted

The runs: DIR/run00, DIR/run01, ... are the runs of the pass in the order of their shares (host/s4_4_states.py): run k
is the set s4_4a<k>. The state of the chain is the stored runs and nothing else. Each run is taken from its files and
judged again from its raw words, against the plan of that run, before it is relied on; what a stored run must show of
the image, the design, the lists and the write block it was made with, and of the word it was given for COR1, is what
the chain of S4.3 asks (host/s4_3_chain.py, `bound`, used here and not changed).

**Run 0 is made alone.** No further run is started before DIR/run00 is committed to git as it stands. Until then the
chain is "held", which is not a halt.

Then run after run, as long as each went through, passes, has both cells of its table following, and **showed bit 5
of the status after exactly the records it was said to** (section 49). A run in which bit 5 showed otherwise is a
passing run, and the chain halts at it: going on is the owner's to say.

Every run of the pass writes the last frame of the RAM's column — the second frame of that write is a frame of the
column after. S4.3 made such writes at the owner's word; the owner's word for the pass is the word for these.

**Anything else halts it, and nothing is run again**: a run directory that does not hold a passing run stays where it
is until someone has looked and moved it. After a halt in a run that wrote, the board is switched off and on by hand
before anything else is done with it (section 13, point 7): the chain says so and does nothing about it.

It is complete when every run is stored and the runs together are the pass: every address of block type 0 the census
has, read in exactly one run, and every frame of it held, in each of the three states, to the frame S2.2 stored.
What the pass found is then in DIR/chain.json, under "closing".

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
import s2_2_shares  # noqa: E402
import s4_3_chain  # noqa: E402
import s4_4_judge  # noqa: E402
import s4_4_states as st4  # noqa: E402
import status_seen  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, declared, ready  # noqa: E402,F401
from s4_3_chain import AFTER_A_HALT, bound, crc  # noqa: E402,F401

KIND = st4.PASS
STATES = len(st4.STATES)


def refusal(k: int, out: Path) -> str:
    """What the run script says if it would refuse run k of the pass into this directory, from its own dry run."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", st4.set_name(KIND, k), "--out", str(out), "--dry-run"],
                       capture_output=True, text=True)
    return "" if r.returncode == 0 else ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1]


def read_run(d: Path, k: int, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan of
    run k of the pass (`exp`: its set, with the word for COR1). Everything found wanting is listed in "problems"."""
    stage = st4.set_name(KIND, k)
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
        v = json.loads(json.dumps(s4_4_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), KIND, k)))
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
    frames = v.get("frames") or {}
    bit5 = v.get("bit_5") or {}
    out.update(first_address_read=run.get("first_address_read"), last_address_read=run.get("last_address_read"),
               frames_a_state=frames.get("frames_a_state"), frames_held_to_s2_2=frames.get("held_to_s2_2"),
               frames_of_readings_of_writes_held_to_s2_2=frames.get("frames_of_readings_of_writes_held_to_s2_2"),
               bits_not_as_s2_2_stored=frames.get("bits_that_differ"),
               cells=[row.get("cell") for row in table], cells_that_follow=sum(1 for row in table if row.get("follows")), writes=len(v.get("writes") or []),
               registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               bit_5={"as_said": bit5.get("as_said"), "said_after": len(bit5.get("said_to_show_after_records") or []),
                      "shown_after": len(bit5.get("shown_after_records") or []), "shown_where_it_was_not_said": bit5.get("shown_where_it_was_not_said"),
                      "not_shown_where_it_was_said": bit5.get("not_shown_where_it_was_said"), "nothing_said_of_records": bit5.get("nothing_said_of_records"),
                      "still_set_after_clearing": bit5.get("still_set_after_clearing")})
    if v["verdict"] == "PASS":
        if (run.get("kind"), run.get("run")) != (KIND, k):
            bad(f"the result is of run {run.get('run')} of the part {run.get('kind')}: not the run the chain plans here")
        if not table or out["cells_that_follow"] != len(table):
            bad(f"{out['cells_that_follow']} of the run's {len(table)} cells follow")
        if out["frames_held_to_s2_2"] != STATES * (out["frames_a_state"] or 0) or not out["frames_a_state"]:
            bad(f"{out['frames_held_to_s2_2']} frames were held to what S2.2 stored; the run reads {out['frames_a_state']} in each of {STATES} states")
        if out["bits_not_as_s2_2_stored"] != 0:
            bad(f"{out['bits_not_as_s2_2_stored']} bit(s) of the frames read are not as S2.2 stored them")
        if out["status_bits_other_than_bit_5"]:
            bad(f"A PASSING RUN, and bit(s) {out['status_bits_other_than_bit_5']} of the status showed in it: outside the error mask, not in the status of "
                "any clean run so far, and not bit 5 (python3 host/status_seen.py on the run says where) — going on is the owner's to say")
        if not bit5.get("as_said"):
            bad(f"A PASSING RUN, and bit 5 of the status did not show after exactly the records it was said to: it showed after {out['bit_5']['shown_after']} "
                f"and was said for {out['bit_5']['said_after']} (where not said: {(bit5.get('shown_where_it_was_not_said') or [])[:8]}; said and not shown: "
                f"{(bit5.get('not_shown_where_it_was_said') or [])[:8]}; nothing said of: {(bit5.get('nothing_said_of_records') or [])[:8]}) — the chain "
                "does not go on; going on is the owner's to say")
    return out


def close(runs: list[dict], sets: list[dict], census: dict) -> dict:
    """The runs together: whether they are the pass. Every address of block type 0 the census has lies in exactly one
    run's list of reads; every frame was held to S2.2's in each state."""
    out: dict = {"problems": []}
    bad = out["problems"].append
    try:
        block0 = s2_2_shares.layout(census)["block0"]
    except (ValueError, KeyError, TypeError) as e:
        bad(f"the census cannot be read: {type(e).__name__}: {e}"); return out
    seen: dict[int, int] = {}
    for exp in sets:
        for w in exp.get("list", []):
            word = int(w, 16)
            for far in range(word & 0x0FFFFFFF, (word & 0x0FFFFFFF) + (word >> 28)):
                seen[far] = seen.get(far, 0) + 1
    missing, twice, beyond = sorted(set(block0) - set(seen)), sorted(a for a, n in seen.items() if n > 1), sorted(set(seen) - set(block0))
    if missing:
        bad(f"{len(missing)} address(es) of block type 0 are in no run's list of reads, the first {missing[0]:#010x}")
    if twice:
        bad(f"{len(twice)} address(es) are read in more than one run, the first {twice[0]:#010x}")
    if beyond:
        bad(f"{len(beyond)} address(es) read are none of block type 0 in the census, the first {beyond[0]:#010x}")
    held = sum(r.get("frames_held_to_s2_2") or 0 for r in runs)
    if held != STATES * len(block0):
        bad(f"{held} frames were held to what S2.2 stored; block type 0 has {len(block0)} addresses and the pass {STATES} states")
    cells = sorted({tuple(r.get("cells") or []) for r in runs})
    if len(cells) != 1 or not cells[0]:
        bad(f"the runs do not all turn over the same cells: {cells}")
    out.update(addresses_of_block_type_0=len(block0), addresses_read=len(seen), states=STATES, frames_held_to_s2_2=held,
               bits_not_as_s2_2_stored=sum(r.get("bits_not_as_s2_2_stored") or 0 for r in runs),
               frames_of_readings_of_writes_held_to_s2_2=sum(r.get("frames_of_readings_of_writes_held_to_s2_2") or 0 for r in runs),
               cells_turned_over_in_every_run=list(cells[0]) if len(cells) == 1 else None, writes=sum(r.get("writes") or 0 for r in runs),
               bit_5_shown_after_records=sum((r.get("bit_5") or {}).get("shown_after") or 0 for r in runs),
               what_it_shows="in every state of every run — before, with two cells of the RAM turned over by writes, and after both were turned back — every "
                             "frame of block type 0 read was the frame the stored runs of S2.2 have for its address, but for the two bits turned over",
               what_it_cannot_show="whether the second frame of a stream is written; anything that does not show in a read of a frame of block type 0; "
                                   "block types 1 and 2 (docs/s4_plan.md, section 49)")
    return out


def assess(root: Path, sets: list[dict], knowns: list[dict]) -> dict:
    """Where the chain stored under `root` stands: every run in order, each with the decision taken after it, and then
    one of — "go on" (with the next run), "complete", "halted" (with the reasons). `sets`: the sets of the pass in the
    order of its runs, each as a run is given it; `knowns`: what the judge of each is given."""
    runs = len(sets)
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = sorted(p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name))
    out: dict = {"step": "s4_4a", "runs_planned": runs, "runs": [],
                 "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why), after_a_halt=AFTER_A_HALT); return out

    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > runs:
        return halted(f"{len(names)} run directories for {runs} runs")
    if not sets or len(knowns) != runs:
        return halted("the pass has no sets, or not one record of what is known for each")
    if any((s.get("image_sha256"), s.get("pl_design")) != (sets[0].get("image_sha256"), sets[0].get("pl_design")) for s in sets):
        return halted("the sets of the pass do not declare the same image and the same design")
    held = declared(root, sets[0])
    if held["problems"]:
        return halted(*held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    try:
        planned = st4.plan(KIND, 0, knowns[0], knowns[0]["census"], knowns[0]["ram_map"], knowns[0]["srl_map"], knowns[0]["fours"],
                           knowns[0].get(s4_4_judge.AT_MOST))["runs"]
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
        return halted(f"the runs of the pass cannot be made from what is known: {type(e).__name__}: {e}")
    if planned != runs:
        return halted(f"the census and the stored maps give the pass {planned} runs; {runs} sets were given")
    for k, name in enumerate(names):
        r = read_run(root / name, k, sets[k], knowns[k], held)
        out["runs"].append(r)
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < runs else "complete"
    if len(names) < runs:
        out.update(state="go on", next_run=len(names))
        return out
    out["closing"] = close(out["runs"], sets, knowns[0]["census"])
    if out["closing"]["problems"]:
        return halted(*out["closing"]["problems"])
    out["state"] = "complete"
    return out


def drive(root: Path, sets: list[dict], knowns: list[dict], runner, max_new: int | None = None, say=lambda *_: None, committed=committed,
          refuses=lambda k, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(k, out)` makes
    run k and leaves its files in the directory `out`. After every run the whole chain is assessed again from what is
    stored. Run 0 is made alone: a further run is started only when `committed` finds nothing wanting in run 0's
    directory; no run at all unless the image the run script will load is the one the chain is made with and
    `refuses(k, out)` — on the board the run script's own dry run — has nothing to say against it. Until then the
    chain is "held", which is not a halt; "blocked" beside it says that a run could not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(root, sets, knowns)
        (root / "chain.json").write_text(json.dumps(a, indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            say(f"{last['dir']}: {last['set']}, {last.get('first_address_read')} to {last.get('last_address_read')}, {last.get('writes', '?')} write(s), "
                f"{last.get('frames_held_to_s2_2', '?')} frames held to S2.2's, {last.get('bits_not_as_s2_2_stored', '?')} bit(s) not as stored, bit 5 "
                + ("as said" if (last.get("bit_5") or {}).get("as_said") else "NOT as said" if "bit_5" in last else "?") + f" — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        k = a["next_run"]
        out = root / f"run{k:02d}"
        why, blocked = ready(root, sets[k]) or refuses(k, out), True
        if why:
            why = f"nothing was sent: {why}"
        elif a["runs"]:
            why, blocked = committed(root / "run00"), False
            if why:
                why = f"no further run before run 0 is committed as it stands: {why}"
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


def board_runner(root: Path):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(k: int, out: Path) -> None:
        came_up_fresh(UB, out.name)                      # the reset before the run, as S2.2's chain makes it
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", st4.set_name(KIND, k), "--go", "--out", str(out)],
                           capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def the_pass() -> tuple[list[dict], list[dict]]:
    """The sets of the pass as a run is given them, and what the judge of each is given — as the run script has them."""
    names = [st4.set_name(KIND, k) for k in range(s4_4_judge.RUNS[KIND])]
    return [s1a_run.set_of(name) for name in names], [s1a_run.known_for(name) for name in names]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    try:
        sets, knowns = the_pass()
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the pass cannot be had: {e}"); return 2
    if not a.go:
        state = assess(a.dir, sets, knowns)
    else:
        state = drive(a.dir, sets, knowns, board_runner(a.dir), max_new=a.max_new, say=lambda line: print(line, flush=True),
                      refuses=lambda k, out: (lambda why: f"the run script refuses the run ({why})" if why else "")(refusal(k, out)))
    print(json.dumps({k: v for k, v in state.items() if k != "runs"}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
