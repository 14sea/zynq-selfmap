#!/usr/bin/env python3
"""S4.4e as a chain of its runs, a chain for each round of a part — docs/s4_plan.md, sections 63, 64 and 69.

    s4_4e_chain.py --part zero --dir DIR [--past runNN ..]         say where the chain stored in DIR stands; touches no serial port, writes nothing
    s4_4e_chain.py --part zero --dir DIR --go [--past runNN ..]    go on with it on the board, until it is complete, held or halted
    s4_4e_chain.py --part one --dir DIR ..                         the same for the part with the registers all one
    s4_4e_chain.py --round 2 --round1 DIR1 --part zero --dir DIR ..    the same for round 2 of a part, whose round 1 is stored in DIR1

A part has a run for each word of a frame in which S2.4's map has places that read as they are — four on the stored
map (host/s4_4e_states.py) — made in their order: DIR/run00 is run 0, DIR/run01 run 1, and so on. The state of the chain
is the stored runs and nothing else. Each is taken from its files and judged again from its raw words, against the
plan of that run, before it is relied on; what a stored run must show of the image, the design, the lists and the
write block it was made with, and of the word it was given for COR1, is what the chain of S4.3 asks
(host/s4_3_chain.py, `bound`, used here and not changed).

**The first run is made alone.** No further run is started before DIR/run00 is committed to git as it stands. Until
then the chain is "held", which is not a halt. **No run is made twice.**

Then run after run, as long as each went through and passes. **The chain halts, and going on is the owner's to say,
at a run that**

- passes, and **a place of it is not as section 63 says beforehand** — the design read another output turned, or
  not the place's own, or something stayed after the second write, or the frames read with the last place turned
  over are other than said;
- **stopped at reading C** and has nothing else wrong: a place of this round that did not take its write or did not
  keep it. It is a finding and stays where it is; the run is not made again; the board is switched off and on by
  hand;
- passes or stopped so, and bit 5 of the status did not show after exactly the records it was said to;
- passes or stopped so, and a bit of the status showed that is outside the error mask and in no clean run so far.

The owner's word for going on past such a run is `--past` with its directory, given every time from then on; the
directory must be committed as it stands before a run is made after it.

**Anything else halts it, and nothing is run again**: a run directory that holds neither a run that went through
nor one that stopped at reading C stays where it is until someone has looked and moved it. After a halt in a run
that wrote, the board is switched off and on by hand before anything else is done with it (section 13, point 7):
the chain says so and does nothing about it.

It is complete when every run is stored, none is left to the owner without the owner's word, and the tables
together are the round (host/s4_4e_table.py). Then the description is written (DIR/srl_write_map.json,
schemas/srl_write_map_v1.schema.json): an entry for every place of S2.4's map, those not written with the reason.

**Round 2** (host/s4_4e2_states.py) is a chain of its own, in a directory of its own, with everything above. Its
runs are numbered on from round 1's: DIR/run00 is run 4, and so on. It stands on round 1 of the same part: the
chain stored in DIR1 is taken again from its files — every run judged again from its raw words, against the set
kept with it — and must be complete, and its description the one the program gives of it now; otherwise nothing of
round 2 is run. When round 2 is complete, the description of the two rounds is written (host/s4_4e2_table.py,
schemas/srl_write_map_v2.schema.json): every place of S2.4's map, with the round and the run that wrote it.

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
import s4_1_states as st  # noqa: E402
import s4_4e_judge  # noqa: E402
import s4_4e2_states as st2  # noqa: E402
import s4_4e2_table  # noqa: E402
import s4_4e_states as ste  # noqa: E402
import s4_4e_table  # noqa: E402
import status_seen  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, declared, ready  # noqa: E402,F401
from s4_3_chain import AFTER_A_HALT, bound, crc  # noqa: E402,F401
from s4_4c_chain import OWNERS, STOPPED, WENT, run_dirs  # noqa: E402,F401

RUNS = s4_4e_judge.RUNS
MAP = "srl_write_map.json"
# What is other in round 2: the number of the run stored in run00, how many runs a part has on the stored map (held to
# the rule by `whole`), the rule, and what a complete chain cannot show.
ROUNDS = (1, st2.ROUND)
FIRST = {1: 0, st2.ROUND: RUNS}
N_RUNS = {1: RUNS, st2.ROUND: s4_4e_judge.RUNS_2}
RULE = {1: ste.runs, st2.ROUND: st2.runs}
CANNOT_SHOW = {1: "why a place does what it does; anything of the places not written in this round — the inverted ones, and those "
                  "with another place of their cell in the two frames a write reads back; whether the second frame of a stream is "
                  "written; anything of a frame no run read (docs/s4_plan.md, section 63)",
               st2.ROUND: "why a place of one kind keeps a write and a place of another does not; whether an inverted place, written, was changed for a "
                          "time shorter than a write and the reading after it; whether the second frame of a stream is written; anything of a frame no "
                          "run read (docs/s4_plan.md, sections 63 and 69)"}


def refusal(part: str, k: int, out: Path) -> str:
    """What the run script says if it would refuse run k of the part into this directory, from its own dry run."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", ste.set_name(part, k), "--out", str(out), "--dry-run"],
                       capture_output=True, text=True)
    return "" if r.returncode == 0 else ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1]


def read_run(d: Path, part: str, k: int, exp: dict, known: dict, held: dict) -> dict:
    """One stored run, which is to be run k of the part: what the run script recorded, and the result judged again
    from its raw words against the plan of that run. What is found wanting is listed in "problems"; what the chain
    halts at and leaves to the owner, in "owners". The run's table is kept under "_table" for what is made of it
    afterwards."""
    out: dict = {"dir": d.name, "run": k, "set": ste.set_name(part, k), "outcome": None, "problems": [], "owners": [], "_table": []}
    bad = out["problems"].append
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError):
        bad("there is no run record"); return out
    if not isinstance(rec, dict):
        bad("the run record is not a record"); return out
    if rec.get("stage") != out["set"]:
        bad(f"the run record is of stage {rec.get('stage')}: the runs of a part are made in their order, and this directory is run {k}'s ({out['set']})"); return out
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
        v = json.loads(json.dumps(s4_4e_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), part, k)))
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
    bit5 = v.get("bit_5") or {}
    if v["verdict"] == "PASS":
        out["outcome"] = WENT
    elif run.get("a_named_outcome"):
        out["outcome"] = STOPPED
    else:
        bad(f"the judge says {v['verdict']}: {v['problems'][:3]}"); return out
    out.update(address=run.get("address"), word=run.get("word"), places=len(run.get("places") or []), left_out=run.get("left_out"),
               places_asked=run.get("places_asked"), places_as_said=run.get("places_as_said"), places_not_as_said=run.get("places_not_as_said"),
               the_frames_with_the_last_place_turned_over_are_as_said=run.get("the_frames_with_the_last_place_turned_over_are_as_said"),
               every_place_as_said=run.get("every_place_as_said"), writes=len(v.get("writes") or []), stopped_at_reading_c=run.get("stopped_at_reading_c"),
               registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               counter_largest_step=(v.get("pl") or {}).get("counter_largest_step"),
               bit_5={"as_said": bit5.get("as_said"), "said_after": len(bit5.get("said_to_show_after_records") or []),
                      "shown_after": len(bit5.get("shown_after_records") or []), "shown_where_it_was_said_quiet": bit5.get("shown_where_it_was_said_quiet"),
                      "not_shown_where_it_was_said": bit5.get("not_shown_where_it_was_said"), "nothing_said_of_records": bit5.get("nothing_said_of_records"),
                      "still_set_after_clearing": bit5.get("still_set_after_clearing")})
    # Bits of the status outside the error mask and the word every clean run has had, other than bit 5 (host/status_seen.py):
    # no judge fails a run for one, and none has shown in a run of this stage.
    out["status_bits_other_than_bit_5"] = sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5})
    out["_table"] = v.get("table") or []
    if out["problems"]:
        return out
    owners = out["owners"].append
    if out["outcome"] == STOPPED:
        owners(v["problems"][0])
    elif not run.get("every_place_as_said"):
        owners(f"{len(run.get('places_not_as_said') or [])} place(s) of it are not as section 63 says beforehand (cells {(run.get('places_not_as_said') or [])[:8]}; "
               f"{run.get('places_asked')} of {out['places']} asked; the frames with the last place turned over as said: "
               f"{run.get('the_frames_with_the_last_place_turned_over_are_as_said')})")
    if out["status_bits_other_than_bit_5"]:
        owners(f"bit(s) {out['status_bits_other_than_bit_5']} of the status showed in it: outside the error mask, not in the status of any clean run so far, "
               "and not bit 5 (python3 host/status_seen.py on the run says where)")
    if not bit5.get("as_said"):
        owners(f"bit 5 of the status did not show after exactly the records it was said to: it showed after {out['bit_5']['shown_after']} "
               f"and was said for {out['bit_5']['said_after']} (where said quiet: {(bit5.get('shown_where_it_was_said_quiet') or [])[:8]}; said and not shown: "
               f"{(bit5.get('not_shown_where_it_was_said') or [])[:8]}; nothing said of: {(bit5.get('nothing_said_of_records') or [])[:8]})")
    return out


def whole(sets: list[dict], knowns: list[dict], rnd: int = 1) -> str:
    """Why these are not the sets of a part and what is known for each: "" if there is one of each for each run the
    round's rule gives over S2.4's map, and all declare the same image and the same design."""
    try:
        runs = len(RULE[rnd](knowns[0]["census"], knowns[0]["srl_map"]))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as e:
        return f"the runs of the part cannot be had from what is known: {type(e).__name__}: {e}"
    if len(sets) != runs or len(knowns) != runs:
        return "the part has not a set, and a record of what is known, for each of its runs"
    if any((s.get("image_sha256"), s.get("pl_design")) != (sets[0].get("image_sha256"), sets[0].get("pl_design")) for s in sets):
        return "the sets of the part do not declare the same image and the same design"
    return ""


def assess(root: Path, part: str, sets: list[dict], knowns: list[dict], past: tuple[str, ...] = (), rnd: int = 1, before: dict | None = None,
           map_name: str | None = None) -> dict:
    """Where the chain stored under `root` stands: every run in its order, each with the decision taken after it, and
    then one of — "go on", "complete", "halted" (with the reasons). `sets`: the set of each run as a run is given it;
    `knowns`: what the judge of each is given; `past`: the directories of runs left to the owner, past which the owner
    has said to go on. For round 2, `before`: round 1's chain of the part as `round_1_of` took it again, and
    `map_name`: where S2.4's map is stored, to which round 1's description must be held."""
    names, why = run_dirs(root)
    there = sorted(root.iterdir()) if root.is_dir() else []
    out: dict = {"step": "s4_4e", "round": rnd, "part": part, "runs_planned": len(sets), "runs": [], "past": sorted(set(past)),
                 "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}
    if rnd != 1:
        out["round_1"] = {k: v for k, v in (before or {}).items() if k != "description"}
    if (root / MAP).exists():
        out["write_map_file"] = "there"                  # the driver writes it when the chain is complete and takes it away when it is not

    def halted(*why_: str) -> dict:
        out.update(state="halted", why=list(why_), after_a_halt=AFTER_A_HALT); return out

    if why:
        return halted(why)
    why = whole(sets, knowns, rnd)
    if why:
        return halted(why)
    if rnd != 1:                                         # round 2 stands on round 1 of the part: asked before any run is made or looked at
        if not before or before.get("problems") or not isinstance(before.get("description"), dict):
            return halted(*[f"round 1: {p}" for p in (before or {}).get("problems") or ["its chain was not given"]])
        map_name = s4_4e_judge.named(st.SRL_MAP) if map_name is None else map_name
        try:
            wanting = s4_4e2_table.stands(before["description"], part, knowns[0]["name"], map_name, knowns[0]["census"], knowns[0]["srl_map"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            wanting = [f"round 1's description cannot be held to S2.4's map: {type(e).__name__}: {e}"]
        if wanting:
            return halted(*[f"round 1: {p}" for p in wanting])
    if len(names) > len(sets):
        return halted(f"{len(names)} run directories for {len(sets)} runs")
    held = declared(root, sets[0])
    if held["problems"]:
        return halted(*held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    left: list[str] = []
    for k, name in enumerate(names):
        r = read_run(root / name, part, FIRST[rnd] + k, sets[k], knowns[k], held)
        out["runs"].append(r)
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        if r["owners"]:
            left.append(name)
            if name not in past:
                r["decision"] = "halt: the owner's to say"
                if names[k + 1:]:
                    r["owners"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
                return halted(*[f"{name}: {p}" for p in r["owners"]], f"{name}: " + OWNERS.format(name=name))
            r["decision"] = "gone past, on the owner's word"
        else:
            r["decision"] = "go on"
    stray = sorted(set(past) - set(left))
    if stray:
        return halted(f"--past names {stray}: the chain holds no run there that is left to the owner")
    if len(names) < len(sets):
        out["state"] = "go on"
        return out
    tables = [{"dir": r["dir"], "run": r["run"], "table": r["_table"]} for r in out["runs"]]
    try:
        closing = (s4_4e_table.close(tables, knowns[0]["census"], knowns[0]["srl_map"]) if rnd == 1 else
                   s4_4e2_table.close(tables, knowns[0]["census"], knowns[0]["srl_map"], before["description"], part, knowns[0]["name"], map_name))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
        return halted(f"the tables of the runs cannot be closed over S2.4's map: {type(e).__name__}: {e}")
    out["closing"] = {k: v for k, v in closing.items() if k not in ("rows", "states")}
    out["closing"].update(went_through=[r["run"] for r in out["runs"] if r["outcome"] == WENT],
                          stopped_at_reading_c=[r["run"] for r in out["runs"] if r["outcome"] == STOPPED],
                          what_it_cannot_show=CANNOT_SHOW[rnd])
    out["_closing"] = closing
    if closing["problems"]:
        return halted(*closing["problems"])
    if not out["runs"][-1]["owners"]:
        out["runs"][-1]["decision"] = "complete"
    out["state"] = "complete"
    return out


def written(a: dict) -> dict:
    """The assessment as it is written beside the runs as chain.json: without the tables, which each run's verdict has."""
    b = {k: v for k, v in a.items() if k != "_closing"}
    b["runs"] = [{k: v for k, v in r.items() if k != "_table"} for r in a["runs"]]
    return b


def write_map_file(a: dict, part: str, knowns: list[dict], map_name: str, before: dict | None = None) -> dict:
    """The description of a complete chain: of round 1, the round's; of round 2, the two rounds' (`before`: round 1's
    chain as `round_1_of` took it again)."""
    runs = [{"dir": r["dir"], "run": r["run"], "table": r["_table"], "result_sha256": r["result_sha256"], "address": r["address"], "word": r["word"]}
            for r in a["runs"]]
    if a["round"] == 1:
        return s4_4e_table.write_map(knowns[0], part, runs, knowns[0]["srl_map"], a["_closing"], map_name)
    return s4_4e2_table.write_map(knowns[0], part, runs, knowns[0]["srl_map"], a["_closing"], map_name, before["description"],
                                  {k: before[k] for k in ("dir", "srl_write_map_sha256")}, knowns[0]["census"])


def round_1_of(d: Path, part: str) -> dict:
    """Round 1's chain of the part as it is stored under `d`, taken again from its files — every run judged again
    from its raw words, against the set kept with it — and its description: where it is stored, the checksum of that
    file and what it says ("dir", "srl_write_map_sha256", "description"); or, under "problems", why round 2 cannot
    stand on it: it is not complete, or what is written beside its runs is not what the program gives of them now."""
    names = [ste.set_name(part, k) for k in range(RUNS)]
    try:
        knowns = [s1a_run.known_for(n) for n in names]
        sets = [s1a_run.with_cor1(n, json.loads((d / f"expected_{n}.json").read_text()), kn) for n, kn in zip(names, knowns)]
        chain = json.loads((d / "chain.json").read_text())
        raw = (d / MAP).read_bytes()
        stored = json.loads(raw)
    except (OSError, ValueError) as e:
        return {"dir": s4_4e_judge.named(d), "problems": [f"its chain cannot be read: {type(e).__name__}: {e}"]}
    a = assess(d, part, sets, knowns, tuple(chain.get("past") or ()) if isinstance(chain, dict) else ())
    if a["state"] != "complete":
        return {"dir": s4_4e_judge.named(d), "problems": [f"its chain is not complete: {a['state']}"] + [str(w) for w in a.get("why", [])[:3]]}
    problems = []
    if json.loads(json.dumps(written(a))) != chain:
        problems.append("what is written beside its runs (chain.json) is not what the program gives of them now")
    if json.loads(json.dumps(write_map_file(a, part, knowns, s4_4e_judge.named(st.SRL_MAP)))) != stored:
        problems.append(f"its description ({MAP}) is not what the program gives of its runs now")
    if problems:
        return {"dir": s4_4e_judge.named(d), "problems": problems}
    return {"dir": s4_4e_judge.named(d), "srl_write_map_sha256": hashlib.sha256(raw).hexdigest(), "description": stored}


def said_of(r: dict) -> str:
    """One line of a stored run, for whoever watches the chain."""
    line = f"{r['dir']}: {r['set']}"
    if r["outcome"] is None:
        return line + f" — {r['decision']}"
    return (line + f", {r.get('address')} word {r.get('word')}, {r['outcome']}: {r.get('places_as_said')} of {r.get('places')} places as said beforehand"
            + (f", NOT as said: cells {r['places_not_as_said'][:8]}" if r.get("places_not_as_said") else "")
            + ", bit 5 " + ("as said" if (r.get("bit_5") or {}).get("as_said") else "NOT as said") + f" — {r['decision']}")


def drive(root: Path, part: str, sets: list[dict], knowns: list[dict], runner, past: tuple[str, ...] = (), max_new: int | None = None,
          say=lambda *_: None, committed=committed, refuses=lambda k, out: "", map_name: str | None = None, rnd: int = 1, before: dict | None = None) -> dict:
    """Go on with the chain: run after run until it is complete or halted (or `max_new` runs have been added).
    `runner(k, out)` makes the run of the directory run k — in round 2 the run numbered on from round 1's — and
    leaves its files in the directory `out`. After every run the whole chain is
    assessed again from what is stored. The first run is made alone: a further run is started only when `committed`
    finds nothing wanting in its directory, nor in that of any run the chain goes past on the owner's word; no run at
    all unless the image the run script will load is the one the chain is made with and `refuses(k, out)` — on the
    board the run script's own dry run — has nothing to say against it. Until then the chain is "held", which is not
    a halt; "blocked" beside it says that a run could not be started. When the chain is complete the description is
    written beside the runs; when it is not, one written at an earlier look is taken away."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    if map_name is None:
        map_name = s4_4e_judge.named(st.SRL_MAP)
    while True:
        a = assess(root, part, sets, knowns, past, rnd, before, map_name)
        if a["state"] == "complete":
            (root / MAP).write_text(json.dumps(write_map_file(a, part, knowns, map_name, before), indent=1) + "\n")
            a["write_map_file"] = "there"
        elif a.pop("write_map_file", None):              # of an earlier look at these runs, which no longer stands
            (root / MAP).unlink()
        (root / "chain.json").write_text(json.dumps(written(a), indent=1) + "\n")
        if a["runs"]:
            say(said_of(a["runs"][-1]))
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        k = len(a["runs"])
        out = root / f"run{k:02d}"
        blocked = True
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
            (root / "chain.json").write_text(json.dumps(written(a), indent=1) + "\n")
            return a
        out.mkdir(exist_ok=True)                         # a run that left nothing behind is a run directory without a record: a halt
        added += 1


def board_runner(root: Path, part: str, rnd: int = 1):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(k: int, out: Path) -> None:
        came_up_fresh(UB, out.name)                      # the reset before the run, as S2.2's chain makes it
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", ste.set_name(part, FIRST[rnd] + k), "--go", "--out", str(out)],
                           capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def the_part(part: str, rnd: int = 1) -> tuple[list[dict], list[dict]]:
    """The sets of a round of a part as a run is given them, and what the judge of each is given — as the run script
    has them."""
    numbers = range(FIRST[rnd], FIRST[rnd] + N_RUNS[rnd])
    return ([s1a_run.set_of(ste.set_name(part, k)) for k in numbers], [s1a_run.known_for(ste.set_name(part, k)) for k in numbers])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=ste.PARTS, required=True)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--past", action="append", default=[], metavar="runNN", help="go on past this stored run, which the chain leaves to the owner")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    ap.add_argument("--round", type=int, choices=ROUNDS, default=1, dest="rnd")
    ap.add_argument("--round1", type=Path, metavar="DIR1", help="for round 2: where round 1's chain of the part is stored")
    a = ap.parse_args(argv)
    if (a.rnd == 1) != (a.round1 is None):
        print("REFUSED: round 2 is given round 1's chain of the part (--round1), and round 1 is given none"); return 2
    if a.rnd != 1 and a.part not in st2.PARTS:
        print(f"REFUSED: round 2 is built for the registers all {' and all '.join(st2.PARTS)} (docs/s4_plan.md, section 64, point 12)"); return 2
    if a.rnd != 1 and a.round1.resolve() == a.dir.resolve():
        print("REFUSED: round 2 is stored in a directory of its own"); return 2
    try:
        sets, knowns = the_part(a.part) if a.rnd == 1 else the_part(a.part, a.rnd)
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the part cannot be had: {e}"); return 2
    before = round_1_of(a.round1, a.part) if a.rnd != 1 else None
    if not a.go:
        state = assess(a.dir, a.part, sets, knowns, tuple(a.past), a.rnd, before)
    else:
        state = drive(a.dir, a.part, sets, knowns, board_runner(a.dir, a.part, a.rnd), tuple(a.past), max_new=a.max_new, say=lambda line: print(line, flush=True),
                      refuses=lambda k, out: (lambda why: f"the run script refuses the run ({why})" if why else "")(refusal(a.part, FIRST[a.rnd] + k, out)),
                      rnd=a.rnd, before=before)
    shown = written(state)
    print(json.dumps({k: v for k, v in shown.items() if k != "runs"}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    if state["state"] != "complete" and state.get("write_map_file"):
        print(f"{a.dir / MAP} is there, and the chain is not complete: it is of an earlier look, and is taken away when the chain is driven")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
