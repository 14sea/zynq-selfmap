#!/usr/bin/env python3
"""S3.4, part 2: which place is which probe, as a chain of runs — docs/s3_plan.md, sections 41 to 45.

    s3_4_chain2.py --dir DIR                 say where the chain stored in DIR stands; touches no serial port, writes nothing
    s3_4_chain2.py --dir DIR --go            go on with it on the board, run after run, until it is complete or halted

The runs: DIR/run00, DIR/run01, ... — one for each share of the reads that deliver a frame with a place part 1 found,
as many reads a run as the result area holds 71 times over (s3_4_states.shares; the set s3_4w, --share). Each run
reads its share in 71 states: as loaded, and every word of the probes captured twice — every probe zero; the eleven
codes of a probe's number and the opposite of each; each position one alone; every probe one; the initial values
written back; the kinds driven; every probe zero again. The state of the chain is the stored runs and nothing else.
Each run is taken from its files and judged again from its raw words, against the plan of that run, before it is
relied on; what a stored run must show of the image, the design and both lists it was made with is what the chain of
S2.3 asks.

**What part 1 found chooses the frames and no bit.** Each run's judge makes its classes from the raw words and the
states and then holds part 1's places against them (s3_4_judge.judge_which): every place of part 1 in the frames
read follows one probe, in the sense part 1 found; nothing else follows; no probe is followed twice; as loaded each
reads its probe's initial value. A run in which that is not so does not pass, and the chain halts there and says
which place. Each run is held by its judge to the CTL0 of part 1's runs, and by the chain to the CTL0 of the first.

**By point 10 of section 43 part 2 is released by one word**: no run waits for the one before it to be committed.
`--max-new` stops after so many all the same.

When all runs are stored the chain is closed (`close`). What the closing names, by the numbers section 41 gave
beforehand:

    7   every probe has its one place
    8   a probe has no place, or two: which, and the sites that are not whole — they have no entry in the description

Under either the chain is complete and says so. Beside the outcome and failing nothing: in which sense the places of
each kind of site and of flip-flop read (outcome 9); the prediction of part 0 held against the table, probe by
probe; whether the frames read as loaded where the initial values were written back; after which states bit 5
showed.

A complete chain writes DIR/ff_map.json, the description (schemas/ff_map_v2.schema.json) — an entry for every probe
of every site all eight of whose probes have their place — and DIR/rule.json, the rule those sites obey (s3_4_rule).
Neither is written where no site is whole.

Anything that is not as planned halts the chain, and nothing is run again: a run directory that does not hold a
passing run stays where it is until the owner has it set aside. No database is read and nothing is graded."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s1a_run  # noqa: E402
import s3_4_chain  # noqa: E402
import s3_4_judge  # noqa: E402
import s3_4_predict  # noqa: E402
import s3_4_rule  # noqa: E402
import s3_4_states as st  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, declared, ready  # noqa: E402,F401
from s3_4_chain import NOTE, PREDICTION, board_runner, read_run, refusal  # noqa: E402,F401

KIND = st.WHICH
STAGE = s3_4_judge.SETS[KIND]
STEP = "s3_4, part 2"
RAM_RULE = s3_4_predict.RULE                           # the rule of S2.5, beside which the flip-flops of a SLICEM site are set down
MAP_SCHEMA, MAP_VERSION = "ff_map", 2
WRITTEN = ("ff_map.json", "rule.json")                 # what a complete chain writes beside its runs
RUNS_NAMED = 100                                       # run00 to run99 (RUN_DIR): the names a chain has for its runs
LISTED = 64                                            # of the probes without their one place, how many the closing names; all are counted


def place(e: dict) -> tuple[int, int, int]:
    return int(e["far"], 16), e["word"], e["bit"]


def close(runs: list[dict], known: dict) -> dict:
    """What all runs together say. `runs`: as `assess` has them, each with the bits that follow under "follow"."""
    problems: list[str] = []
    found = st.found_by_part_1(known.get("candidates"), known)
    of = (known.get("candidates") or {}).get("runs")     # the description names part 1's runs: a file without them is not what part 1's chain wrote
    if (not isinstance(of, list) or not of or
            any(not isinstance(r, dict) or not isinstance(r.get("dir"), str) or type(r.get("share")) is not int or not isinstance(r.get("result_sha256"), str) for r in of)):
        problems.append("what part 1 found does not name the runs it is of")
    # What each run's judge holds of its own run, held once more of all of them (as part 1's closing does): this is
    # reached through `assess`, where a run that fails any of it has halted the chain already.
    ctl0 = sorted({r["ctl0"] for r in runs if r.get("ctl0")})
    if len(ctl0) != 1 or any(not r.get("ctl0") for r in runs):
        problems.append(f"CTL0 is not one value over the runs: {ctl0}")
    elif ctl0[0] != known.get("ctl0_in_part_1"):
        problems.append(f"CTL0 read {ctl0[0]} in these runs and {known.get('ctl0_in_part_1')} in part 1's")
    for r in runs:
        bits = r.get("bits") or {}
        if bits.get("none"):
            problems.append(f"{r['dir']}: {bits['none']} bit(s) of no class")
        if bits.get("follows", 0) + bits.get("follows_inverted", 0) != len(r["follow"]):
            problems.append(f"{r['dir']}: the run counts {bits.get('follows', 0) + bits.get('follows_inverted', 0)} bits that follow and writes out {len(r['follow'])}")
    read: dict[str, str] = {}                            # frame -> the run that read it
    for r in runs:
        for far in r["frames_read"]:
            if far in read:
                problems.append(f"{far} was read in {read[far]} and in {r['dir']}: the shares are not apart")
            read[far] = r["dir"]
    not_read = sorted({f"{x[0]:#010x}" for x in found} - set(read))
    if not_read:
        problems.append(f"{len(not_read)} frame(s) with a place of part 1 were read in no run: {not_read[:4]}")
    following = [dict(e, run=r["dir"]) for r in runs for e in r["follow"]]
    if len({place(e) for e in following}) != len(following):
        problems.append("a place follows in two runs: the shares are not apart")
    if {place(e) for e in following} != {x[:3] for x in found} and not problems:   # each run's judge holds it of its own frames
        problems.append("the bits that follow in the runs are not the places part 1 found")
    theirs = {x[:3]: (x[3], x[4]) for x in found}
    other = [e for e in following if place(e) in theirs and (e["inverted"], e["as_loaded"]) != theirs[place(e)]]
    if other:
        problems.append(f"{len(other)} place(s) follow in another sense, or read otherwise as loaded, than part 1 found: the first at "
                        f"{other[0]['far']} word {other[0]['word']} bit {other[0]['bit']}")
    by_probe: dict[int, list[dict]] = {}
    for e in following:
        by_probe.setdefault(e["probe"], []).append(e)
    none = [p for p in range(st.PROBES) if p not in by_probe]
    twice = sorted(p for p, its in by_probe.items() if len(its) > 1)
    table = {p: its[0] for p, its in by_probe.items() if len(its) == 1}
    whole = s3_4_rule.whole_sites(table)
    at = known["probes"]["at"]
    senses: dict[str, dict[str, int]] = {}
    for p, e in sorted(table.items()):
        k = senses.setdefault(f"{at[p // st.POSITIONS]['kind_of_site']}, {at[p // st.POSITIONS]['primitive']}", {"inverted": 0, "as_it_is": 0})
        k["inverted" if e["inverted"] else "as_it_is"] += 1
    if not none and not twice:
        outcome = f"7: every one of the {st.PROBES} probes has its one place; {sum(1 for e in table.values() if e['inverted'])} of them read inverted"
    else:
        outcome = (f"8: {len(none)} probe(s) have no place and {len(twice)} have more than one; {len(whole)} of the {st.SITES} sites are whole and are "
                   "described, the others have no entry")
    out = {"problems": problems, "probes_in_the_design": st.PROBES, "places_of_part_1": len(found), "follow": len(following),
           "probes_with_one_place": len(table), "probes_without_a_place": len(none), "probes_with_more_than_one": len(twice),
           "probes_without_a_place_listed": none[:LISTED], "probes_with_more_than_one_listed": twice[:LISTED],
           "sites_whole": len(whole), "sites_not_whole": [at[s]["name"] for s in range(st.SITES) if s not in whole],
           "outcome": outcome, "inverted_by_kind": senses,
           "frames_read": len(read), "ctl0": sorted({r["ctl0"] for r in runs if r.get("ctl0")}), "ctl0_in_part_1": known.get("ctl0_in_part_1"),
           "as_loaded_again": {r["dir"]: r["as_loaded_again"] for r in runs},
           "bit_5_after_states": {r["dir"]: r["bit_5_after_states"] for r in runs if r["bit_5_after_states"]},
           "bit_5_still_set_after_clearing": {r["dir"]: r["bit_5_still_set_after_clearing"] for r in runs if r["bit_5_still_set_after_clearing"]},
           "table": table}
    if "prediction" in known:                            # held against what was said before the board was asked; it decides nothing
        try:
            out["prediction"] = s3_4_predict.held_by_part_2(known["prediction"], table, known["census"])
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            problems.append(f"the prediction of part 0 cannot be held against the table: {type(e).__name__}: {e}")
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
        every = st.shares(KIND, known, known["census"], known.get("candidates"))
    except (ValueError, KeyError, TypeError) as e:
        return halted(f"the shares cannot be made from what is known: {type(e).__name__}: {e}")
    out["shares"] = len(every)
    if len(every) > RUNS_NAMED:
        return halted(f"{len(every)} shares: more runs than there are names of run directories (run00 to run{RUNS_NAMED - 1})")
    if root.is_dir() and any((root / name).exists() for name in WRITTEN):
        out["description_files"] = "there"               # the driver writes them when the chain is complete and takes them away when it is not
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
        v = r.pop("verdict", None) or {}
        f = v.get("finding") or {}
        r.update(follow=f.get("follow", []), frames_read=f.get("frames_read", []), as_loaded_again=f.get("as_loaded_again"),
                 bit_5_after_states=f.get("bit_5_after_states") or [], criterion=v.get("criterion"),
                 changed=len(f.get("changed", [])), restless=len(f.get("restless", [])))
        out["runs"].append(r)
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
    try:
        closing = close(out["runs"], known)
    except (ValueError, KeyError, TypeError) as e:
        return halted(f"the runs cannot be closed: {type(e).__name__}: {e}")
    out["closing"] = closing
    if closing["problems"]:
        return halted(*closing["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment without the lists of places: what is written beside the runs as chain.json."""
    b = {**a, "runs": [{k: v for k, v in r.items() if k != "follow"} | {"follow": len(r.get("follow", []))} for r in a["runs"]]}
    if "closing" in a:
        b["closing"] = {k: v for k, v in a["closing"].items() if k != "table"}
    return b


def the_map(a: dict, known: dict) -> dict | None:
    """The description (schemas/ff_map_v2.schema.json): for every site all eight of whose probes have their one place,
    probe by probe, where its captured state reads and in which sense. Written of a complete chain and of no other;
    None where no site is whole."""
    if a.get("state") != "complete":
        raise ValueError("no description is written of a chain that is not complete")
    c = a["closing"]
    table, at, positions = c["table"], known["probes"]["at"], known["probes"]["positions"]
    whole = s3_4_rule.whole_sites(table)
    if not whole:
        return None
    entries = []
    for s in whole:
        for k in range(st.POSITIONS):
            e = table[st.POSITIONS * s + k]
            entries.append({"probe": st.POSITIONS * s + k, "site": s, "name": at[s]["name"], "kind_of_site": at[s]["kind_of_site"], "primitive": at[s]["primitive"],
                            "cell": at[s]["cells"][k], "position": positions[k], "initial_value": int(at[s]["init"], 16) >> k & 1,
                            "far": e["far"], "word": e["word"], "bit": e["bit"], "inverted": e["inverted"], "as_loaded": e["as_loaded"], "run": e["run"]})
    part_1 = known.get("candidates") or {}
    return {"schema": MAP_SCHEMA, "schema_version": MAP_VERSION, "label": "closed-book in its programs", "note": NOTE,
            "what": "where the captured state of each flip-flop of the probe design's sites reads in configuration memory, in block type 0, through PCAP "
                    "(docs/s3_plan.md, section 41). A place is an address the device named, a word of the frame read there (0 the first), and a bit of that "
                    "word (0 the least significant). Inverted: the bit reads one where the flip-flop held zero. Each place read at every one of 70 "
                    "captures what its flip-flop held then, in that sense — the kinds driven among them — and as loaded the flip-flop's initial value.",
            "design": known["name"],
            "named_by": "the design's record; the names of the sites, of their kinds, of the kinds of flip-flop and of the positions are Vivado's, and the build "
                        "fails unless each probe is on its position and of its site's kind",
            "sites_described": len(whole), "sites_of_the_design_not_described": c["sites_not_whole"],
            "runs": [{"dir": r["dir"], "share": r["share"], "result_sha256": r["result_sha256"], "frames_read": r["frames_read"]} for r in a["runs"]],
            "ctl0": c["ctl0"][0] if len(c["ctl0"]) == 1 else None,
            "part_1": {"candidates": part_1.get("candidates"), "runs": part_1.get("runs")},
            "held_against": "the places part 1 found (docs/s3_plan.md, section 41): the same places, each in the same sense",
            "says_nothing_of": "any site that is not listed; latches; where the bits lie that make a flip-flop one kind or another; how a position's name "
                               "relates to where its place lies — the rule beside this says what the sites listed have in common, and no more",
            "entries": entries}


def written(a: dict, known: dict) -> dict[str, dict]:
    """What a complete chain writes beside its runs: the description and the rule — nothing where no site is whole."""
    m = the_map(a, known)
    if m is None:
        return {}
    return {"ff_map.json": m, "rule.json": s3_4_rule.rule(a["closing"]["table"], known, known["census"], known.get("ram_rule"))}


def drive(root: Path, base: dict, known: dict, runner, max_new: int | None = None, say=lambda *_: None, refuses=lambda share, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(share, out)`
    makes the run of that share and leaves its files in the directory `out`. After every run the whole chain is
    assessed again from what is stored. No run is started unless the image the run script will load is the one the
    chain is made with and `refuses(share, out)` — on the board the run script's own dry run — has nothing to say
    against it; then the chain is "held" and "blocked", which is not a halt."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(root, base, known)
        docs = written(a, known) if a["state"] == "complete" else {}
        if docs:
            for name, doc in docs.items():
                (root / name).write_text(json.dumps(doc, indent=1) + "\n")
            a["description_files"] = "there"
        elif a.pop("description_files", None):            # of an earlier look at these runs, which no longer stands — or of runs no site of which is whole
            for name in WRITTEN:
                (root / name).unlink(missing_ok=True)
            say("ff_map.json and rule.json taken away: " + ("the chain is complete and no site is whole in it" if a["state"] == "complete" else
                                                            "the chain is not complete as it is stored now"))
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            bits = last.get("bits") or {}
            say(f"{last['dir']}: share {last['share']}, {last.get('frames', '?')} addresses, {bits.get('follows', '?')} bit(s) follow a probe and "
                f"{bits.get('follows_inverted', '?')} inverted, {bits.get('changed', '?')} changed, {bits.get('restless', '?')} restless, "
                f"{bits.get('none', '?')} of no class — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        out = root / f"run{a['next_run']:02d}"
        why = ready(root, base) or refuses(a["next_share"], out)
        if not why:
            if not a["runs"] and not (root / KEPT_IMAGE).exists():   # the image every run of this chain is to be made with, kept with them
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
            try:
                runner(a["next_share"], out)
            except RuntimeError as e:                    # the runner could not begin (the board did not come up fresh): nothing was run
                why = str(e)
        else:
            why = f"nothing was sent: {why}"
        if why:
            a.update(held=why, blocked=True)
            (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
            return a
        out.mkdir(exist_ok=True)                         # a run that left nothing behind is a run directory without a record: a halt
        added += 1


def known_of_the_device() -> dict:
    """What the chain is given on the board: what the run script holds a run to; the prediction made before the board
    was asked, which decides nothing; and the rule of S2.5, beside which the rule of this step is set down."""
    return dict(s1a_run.known_for(STAGE), prediction=json.loads(PREDICTION.read_text()), ram_rule=json.loads(RAM_RULE.read_text()))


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
        state = drive(a.dir, base, known, board_runner(a.dir, STAGE), max_new=a.max_new, say=lambda line: print(line, flush=True),
                      refuses=lambda share, out: (lambda why: f"the run script refuses the run ({why})" if why else "")(refusal(STAGE, share, out)))
    print(json.dumps({k: v for k, v in brief(state).items() if k != "runs"}, indent=1))
    if state["state"] != "complete" and state.get("description_files"):
        print("NOTE: a description lies beside these runs, and the chain is not complete as it is stored now: it does not stand")
    elif state.get("description_files") and not written(state, known):
        print("NOTE: a description lies beside these runs, and no site is whole in the chain as it is stored now: it does not stand")
    if state.get("held"):
        print(f"HELD: {state['held']}")
    print(f"{len(state['runs'])} run(s) stored of {state['shares']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
