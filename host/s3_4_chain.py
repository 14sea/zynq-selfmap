#!/usr/bin/env python3
"""S3.4, part 1: where the flip-flops of the design s3b show, as a chain of runs — docs/s3_plan.md, sections 41 to 45.

    s3_4_chain.py --dir DIR                 say where the chain stored in DIR stands; touches no serial port, writes nothing
    s3_4_chain.py --dir DIR --go            go on with it on the board, run after run, until it is complete, held or halted

The runs: DIR/run00, DIR/run01, ... — one for each share of the census's addresses of block type 0, whole columns in
the census's order, as many reads as the result area holds seven times over (s3_4_states.shares; the set s3_4f,
--share): S3.2's nineteen. Each run reads its share seven times: as loaded, and after each of six captures — every
probe of the design s3b zero, one, zero, each level captured twice. The state of the chain is the stored runs and
nothing else. Each run is taken from its files and judged again from its raw words, against the plan of that run,
before it is relied on; what a stored run must show of the image, the design and both lists it was made with is what
the chain of S2.3 asks.

**The first run is made alone**, and no second before the first is committed to git as it stands. Until then the chain
is "held", which is not a halt. (By point 10 of section 43 the owner's word for the first run and for the other
eighteen are two words: the first is `--max-new 1`.)

**The first run is held to the CTL0 of S2.2's runs**, under which the census's shares were read; a run under another
halts the chain there, and so does a later run that reads another than the first.

From each stored run its bits are taken by class (s3_4_judge.judge_find, which sorts them as S3.2 did): untouched,
changed, candidate, restless. A run with a bit of none of these does not pass, and the chain halts there.

When all runs are stored the chain is closed (`close`). What the closing names, by the numbers section 41 gave
beforehand:

    1   1,776 candidates: as many as the design has probes
    2   fewer: some kind of flip-flop, or some kind of site, is not seen
    3   more: something else in the design holds what the probes hold at every capture

Under each of them the chain is complete and says so; what next is the owner's. Beside the outcome and failing
nothing: the prediction of part 0 held against the places found (section 41's outcome 4: a miss is a finding); how
many bits changed and how many are restless, with their places (outcome 6); what the candidates read as loaded;
after which records bit 5 showed.

A complete chain writes DIR/candidates.json: the places of the candidates, with what each read as loaded and
whether it follows inverted. Which probe a candidate is, nothing here says: that is part 2's.

Anything that is not as planned halts the chain, and nothing is run again: a run directory that does not hold a
passing run stays where it is until the owner has it set aside. No database is read and nothing is graded."""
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
import s3_4_judge  # noqa: E402
import s3_4_predict  # noqa: E402
import s3_4_states as st  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, crc, declared, ready  # noqa: E402,F401
from s2_3_chain import bound  # noqa: E402,F401

KIND = st.FIND
STAGE = s3_4_judge.SETS[KIND]
STEP = st.STEP_OF_PART_1
PREDICTION = ROOT / "evidence" / "s3_4_prediction_2026-12-02" / "prediction.json"
CLASSES = ("candidates", "changed", "restless", "none")   # the classes of bits whose places a run's verdict writes out
NOTE = ("No program that made this reads a database or a number of the part. Its author was shown the database's lines for the flip-flops "
        "of sites of this kind in the grading of S2 (docs/s2_plan.md, section 58) and did not keep them; that is said here as that "
        "section requires.")


def refusal(stage: str, share: int, out: Path) -> str:
    """What the run script says if it would refuse the run of this share into this directory, from its own dry run,
    which sends nothing and makes nothing."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", stage, "--share", str(share), "--out", str(out), "--dry-run"],
                       capture_output=True, text=True)
    return "" if r.returncode == 0 else ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1]


def read_run(d: Path, kind: str, share: int, exp: dict, known: dict, held: dict) -> dict:
    """One stored run of either part of the step: what the run script recorded, and the result judged again from its
    raw words against the plan of that share (`exp`: the set with the plan's lists). Everything found wanting is
    listed in "problems"; the verdict is kept under "verdict" for what is made of it afterwards."""
    stage = s3_4_judge.SETS[kind]
    out: dict = {"dir": d.name, "kind": kind, "share": share, "problems": []}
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
    if type(plan.get("share")) is not int or (plan.get("kind"), plan.get("share")) != (kind, share):   # `true` is equal to one and is no share
        bad(f"the run is {plan.get('kind')}, share {plan.get('share')}; the chain plans {kind}, share {share} for it")
    for p in bound(rec, d, exp, held):
        bad(p)
    if rec.get("restart"):
        bad(f"a reply showed an exception or a restart: {rec['restart']}")
    if not rec.get("went"):
        bad("the prober was not started")
    if rec.get("stop"):
        bad(f"the run script stopped: {rec['stop']}")
    if rec.get("judge_error"):
        bad(f"the judge ended in an error when the run was made: {rec['judge_error']}")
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
    v = json.loads(json.dumps(s3_4_judge.JUDGES[kind](words, known, s1a_run.planned_words(exp))))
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
    if v["verdict"] == "PASS" and (run.get("kind"), run.get("share")) != (kind, share):
        bad(f"the result is of {run.get('kind')}, share {run.get('share')}: not the run the chain plans here")
    f = v.get("finding") or {}
    out.update(reads=exp["plan"]["reads"], frames=f.get("frames"), first=exp["plan"]["first"], last=exp["plan"]["last"], bits=f.get("bits") or {},
               ctl0=(v.get("registers", {}).get("CTL0", {}) or {}).get("value"),
               bit_5_shown_after_records=(v.get("bit_5") or {}).get("shown_after_records", []),
               bit_5_still_set_after_clearing=(v.get("bit_5") or {}).get("still_set_after_clearing", []))
    out["verdict"] = v
    return out


def place(e: dict) -> tuple[int, int, int]:
    return int(e["far"], 16), e["word"], e["bit"]


def close(runs: list[dict], known: dict) -> dict:
    """What all runs together say."""
    lay = s2_2_shares.layout(known["census"])
    probes = st.PROBES
    problems: list[str] = []
    frames = sum(r["frames"] or 0 for r in runs)
    if frames != len(lay["block0"]):
        problems.append(f"the runs read {frames} addresses; block type 0 has {len(lay['block0'])} in the census")
    found = [dict(e, run=r["dir"]) for r in runs for e in r["candidates"]]
    if len({place(e) for e in found}) != len(found):
        problems.append("a place is a candidate in two runs: the shares are not apart")
    total = {name: sum((r["bits"] or {}).get(name, 0) for r in runs) for name in ("untouched", "changed", "candidate", "candidate_inverted", "restless", "none")}
    n = total["candidate"] + total["candidate_inverted"]
    if n != len(found):
        problems.append(f"the runs count {n} candidates and write out {len(found)}")
    if total["none"]:                                    # the judge fails such a run and the chain halts at it: asked here too, of whatever is given
        problems.append(f"the runs have {total['none']} bit(s) of no class: no run with one passes, and these are taken for runs that passed")
    listed = {name: [dict(e, run=r["dir"]) for r in runs for e in r[name]] for name in ("changed", "restless")}
    # what the candidates read as loaded, each taken in its own sense: by UG470's sentence, the initial value of the
    # flip-flop it follows. Set down; the design's probes have `ones` ones among their initial values.
    senses = [e["as_loaded"] ^ int(e["inverted"]) for e in found]
    ones = sum(bin(init).count("1") for _, init in st.sites(known))
    if n == probes:
        outcome = (f"1: {n} candidates, as many as the design has probes ({total['candidate_inverted']} inverted); as loaded, each in its own sense, "
                   f"{sum(senses)} of them read one — the probes' initial values have {ones} ones")
    elif n < probes:
        outcome = (f"2: {n} candidates, fewer than the design's {probes} probes: some kind of flip-flop, or some kind of site, is not seen"
                   + ("" if n else f" — {total['changed']} bit(s) changed and are the same at every capture, {total['restless']} are restless, and none follows the probes"))
    else:
        outcome = f"3: {n} candidates, more than the design's {probes} probes: something else in the design holds what the probes hold at every capture"
    by_frame: dict[str, int] = {}
    for e in found:
        by_frame[e["far"]] = by_frame.get(e["far"], 0) + 1
    out = {"problems": problems, "addresses_read": frames, "probes_in_the_design": probes, "candidates": n, "candidates_inverted": total["candidate_inverted"],
           "bits": total, "outcome": outcome, "candidates_read_one_as_loaded_in_their_sense": sum(senses), "ones_among_the_probes_initial_values": ones,
           "ctl0": sorted({r["ctl0"] for r in runs if r.get("ctl0")}), "ctl0_in_s2_2": known.get("ctl0_in_s2_2"),
           "frames_with_candidates": dict(sorted(by_frame.items())),
           "changed_listed": len(listed["changed"]), "restless_listed": len(listed["restless"]),
           "bit_5": {r["dir"]: r["bit_5_shown_after_records"] for r in runs if r["bit_5_shown_after_records"]},
           "bit_5_still_set_after_clearing": {r["dir"]: r["bit_5_still_set_after_clearing"] for r in runs if r["bit_5_still_set_after_clearing"]},
           "found": found, "changed": listed["changed"], "restless": listed["restless"]}
    if "prediction" in known:                            # held against what was said before the board was asked; it decides nothing
        try:
            out["prediction"] = s3_4_predict.held_by_part_1(known["prediction"], found, known["census"])
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            problems.append(f"the prediction of part 0 cannot be held against what was found: {type(e).__name__}: {e}")
    return out


def assess(root: Path, base: dict, known: dict) -> dict:
    """Where the chain stored under `root` stands: every run in order, each with the decision taken after it, and then
    one of — "go on" (with the share of the next run), "complete" (with what all runs together say), "halted" (with the
    reasons). `base`: the set as the tests wrote it, without a plan."""
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = sorted(p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name))
    out: dict = {"step": STEP, "shares": None, "runs": [], "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why)); return out
    try:
        every = st.shares(KIND, known, known["census"])
    except (ValueError, KeyError, TypeError) as e:
        return halted(f"the shares cannot be made from what is known: {type(e).__name__}: {e}")
    out["shares"] = len(every)
    if root.is_dir() and (root / "candidates.json").exists():
        out["candidates_file"] = "there"                 # the driver writes it when the chain is complete and takes it away when it is not
    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > len(every):
        return halted(f"{len(names)} run directories for {len(every)} shares")
    held = declared(root, base)
    if held["problems"]:
        return halted(*held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    for k, name in enumerate(names):
        try:
            exp = s1a_run.with_plan(STAGE, base, k, known)
        except ValueError as e:
            return halted(f"no plan can be made for {name}: {e}")
        r = read_run(root / name, KIND, k, exp, known, held)
        f = (r.pop("verdict", None) or {}).get("finding") or {}
        r.update({name_: f.get(name_, []) for name_ in CLASSES})
        bits = r.get("bits") or {}
        if not r["problems"] and len(r["candidates"]) != bits.get("candidate", 0) + bits.get("candidate_inverted", 0):
            r["problems"].append(f"the run has {bits.get('candidate', 0) + bits.get('candidate_inverted', 0)} candidates and its verdict writes out "
                                 f"{len(r['candidates'])}: more than a verdict lists")
        out["runs"].append(r)
        if not r["problems"] and k == 0 and (not known.get("ctl0_in_s2_2") or r.get("ctl0") != known["ctl0_in_s2_2"]):
            r["problems"].append(f"CTL0 read {r.get('ctl0')} in the first run and {known.get('ctl0_in_s2_2')} in the runs of S2.2, under which the census's shares were read")
        if not r["problems"] and k > 0 and r.get("ctl0") != out["runs"][0].get("ctl0"):
            r["problems"].append(f"CTL0 read {r.get('ctl0')} in this run and {out['runs'][0].get('ctl0')} in the first run")
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < len(every) else "complete"
    if len(names) < len(every):
        out.update(state="go on", next_run=len(names), next_share=len(names))
        return out
    closing = close(out["runs"], known)
    out["closing"] = closing
    if closing["problems"]:
        return halted(*closing["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment without the lists of places: what is written beside the runs as chain.json."""
    b = {**a, "runs": [{k: v for k, v in r.items() if k not in CLASSES} | {name: len(r.get(name, [])) for name in CLASSES} for r in a["runs"]]}
    if "closing" in a:
        b["closing"] = {k: v for k, v in a["closing"].items() if k not in ("found", "changed", "restless")}
    return b


def candidates_file(a: dict, known: dict) -> dict:
    """What a complete chain found, as it is written out."""
    c = a["closing"]
    return {"schema": st.FOUND_BY, "schema_version": 1, "label": "closed-book in its programs", "note": NOTE,
            "what": f"bits of configuration memory, in block type 0, that followed the {st.PROBES} probes of the design s3b through six captures — every "
                    "probe zero, one, zero, each level captured twice — and what each read before any capture (docs/s3_plan.md, section 41, "
                    "part 1). A place is an address the device named, a word of the frame read there (0 the first), and a bit of that word (0 the "
                    "least significant). Which probe a place follows is not said: every probe held the same at every capture.",
            "design": known.get("name"), "probes_in_the_design": c["probes_in_the_design"], "candidates": c["candidates"],
            "candidates_inverted": c["candidates_inverted"], "outcome": c["outcome"], "bits": c["bits"],
            "runs": [{"dir": r["dir"], "share": r["share"], "result_sha256": r["result_sha256"]} for r in a["runs"]],
            "frames_with_candidates": c["frames_with_candidates"], "places": c["found"],
            "changed_and_the_same_at_every_capture": c["changed"], "restless": c["restless"]}


def drive(root: Path, base: dict, known: dict, runner, max_new: int | None = None, say=lambda *_: None, committed=committed,
          refuses=lambda share, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(share, out)`
    makes the run of that share and leaves its files in the directory `out`. After every run the whole chain is
    assessed again from what is stored. The first run is made alone: a second is started only when `committed` finds
    nothing wanting in the first run's directory; and no run at all unless the image the run script will load is the
    one the chain is made with and `refuses(share, out)` — on the board the run script's own dry run — has nothing to
    say against it. Until then the chain is "held", which is not a halt; "blocked" beside it says that a run could not
    be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(root, base, known)
        if a["state"] == "complete":
            (root / "candidates.json").write_text(json.dumps(candidates_file(a, known), indent=1) + "\n")
            a["candidates_file"] = "there"
        elif a.pop("candidates_file", None):              # of an earlier look at these runs, which no longer stands
            (root / "candidates.json").unlink()
            say("candidates.json taken away: the chain is not complete as it is stored now")
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            bits = last.get("bits") or {}
            say(f"{last['dir']}: share {last['share']}, {last.get('frames', '?')} addresses, {bits.get('candidate', '?')} candidate(s) and "
                f"{bits.get('candidate_inverted', '?')} inverted, {bits.get('changed', '?')} changed, {bits.get('restless', '?')} restless, "
                f"{bits.get('none', '?')} of no class — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        out = root / f"run{a['next_run']:02d}"
        why, blocked = ready(root, base) or refuses(a["next_share"], out), True
        if why:
            why = f"nothing was sent: {why}"
        elif a["runs"]:
            why, blocked = committed(root / "run00"), False
            if why:
                why = f"no second run before the first is committed: {why}"
        if not why:
            if not a["runs"] and not (root / KEPT_IMAGE).exists():   # the image every run of this chain is to be made with, kept with them
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
            try:
                runner(a["next_share"], out)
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


def board_runner(root: Path, stage: str = STAGE):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(share: int, out: Path) -> None:
        came_up_fresh(UB, out.name)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", stage, "--share", str(share), "--go", "--out", str(out)],
                           capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def known_of_the_device() -> dict:
    """What the chain is given on the board: what the run script holds a run to, and the prediction made before the
    board was asked — which decides nothing and is only held against what is found."""
    return dict(s1a_run.known_for(STAGE), prediction=json.loads(PREDICTION.read_text()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    try:
        base = json.loads(s1a_run.STAGES[STAGE]["expected"].read_text())
        known = known_of_the_device()
    except (OSError, ValueError) as e:                   # the set is not made, or what the chain is given cannot be read
        print(f"REFUSED: {e}"); return 2
    if not a.go:
        state = assess(a.dir, base, known)
    else:
        state = drive(a.dir, base, known, board_runner(a.dir), max_new=a.max_new, say=lambda line: print(line, flush=True),
                      refuses=lambda share, out: (lambda why: f"the run script refuses the run ({why})" if why else "")(refusal(STAGE, share, out)))
    print(json.dumps({k: v for k, v in brief(state).items() if k != "runs"}, indent=1))
    if state["state"] != "complete" and state.get("candidates_file"):
        print("NOTE: a candidates.json lies beside these runs, and the chain is not complete as it is stored now: it does not stand")
    if state.get("held"):
        print(f"HELD: {state['held']}")
    print(f"{len(state['runs'])} run(s) stored of {state['shares']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
