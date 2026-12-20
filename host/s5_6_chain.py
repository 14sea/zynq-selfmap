#!/usr/bin/env python3
"""S5.6 as two chains of runs — docs/s5_plan.md, sections 21 and 22.

    s5_6_chain.py --part 1|2                    say where that part's chain stands; touches no serial port, writes nothing
    s5_6_chain.py --part 1|2 --go [--max-new N] go on with it on the board, run after run, until it is complete, held or halted
    --dir DIR                                   another directory than evidence/s5_6a_17A6 (part 1), evidence/s5_6b_17A6 (part 2)

The state of a chain is its stored runs and nothing else. Each run is taken from its files and judged again from its
raw words, against the plan of that run, before it is relied on; what its record must show — the image, the design,
the lists, the word for COR1 — is what the chains before ask.

**Part 1, six runs, one a member; nothing is written to the device.** Run after run, as long as each went through,
passes, has every one of the 64 LUTs holding the member's digit by S5.2's table, showed no bit of the status that no
clean run has shown, and read STAT, COR0 and the die's number as run 0 did. Bit 5 is set down and holds nothing up.
Complete: the six are stored; then what they found is written (DIR/as_loaded.json) — what part 2 is held to.

**Part 2, 24 runs, sixteen LUTs of one member each, 32 writes.** It is not begun before part 1 stands complete as it is
stored — its runs taken again from their raw words here — and its directory is committed to git as it stands. Then
run after run, as long as each went through, passes, has every one of its LUTs following, showed no bit of the status
that no clean run has shown, **showed bit 5 after every record it was said for and after no other** (a record of
which nothing can be said halts it too), and read STAT, COR0 and the die's number as run 0 of part 1 did. A run in
which one of the last three is otherwise is a passing run, and the chain halts at it: going on is the owner's to say.
Complete: the 24 are stored and their tables together are the 64 LUTs in each of the six members, each once and
following. Then the graph is read from the tables of both parts (host/s5_6_find.py) and written (DIR/graph.json),
with what it cost. An input the finding lists is no halt: the graph is without it, and says so.

**No program of the two chains is given what hangs on what in the design.** Holding the graph to the design's nets is
another program (host/s5_6_compare.py), which runs only where the graph is in git.

**Run 0 of each part is made alone.** No further run is started before DIR/run00 is committed to git as it stands;
until then the chain is "held", which is not a halt.

**Anything else halts it, and nothing is run again**: a run directory that does not hold a passing run stays where it
is until someone has looked and moved it. After a halt in a run that wrote, the board is switched off and on by hand
before anything else is done with it: the chain says so and does nothing about it.

The sets are kept with the runs, with the image, before the first is made, and the runs are held to these from then on."""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s1a_run  # noqa: E402
import s2_3_chain  # noqa: E402
import s4_3_chain  # noqa: E402
import s5_6_find  # noqa: E402
import s5_6_judge  # noqa: E402
import s5_6_states as st  # noqa: E402
import status_seen  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, committed, crc, declared, ready  # noqa: E402

DIRS = {1: s5_6_judge.PART_1, 2: ROOT / "evidence" / "s5_6b_17A6"}
NAMES = {1: [st.set_of(m) for m in st.MEMBERS], 2: [st.set_name(r) for r in range(st.RUNS)]}
FOUND = {1: s5_6_judge.FOUND_BY_PART_1, 2: "graph.json"}
TIMES = "times.json"                                             # how long each run took on the board, as the driver measured it
IMAGE_WORDS = ("image_sha256", "image_crc32", "image_bytes")     # the only words in which a set kept with the runs may differ from the build's
AFTER_A_HALT = "if the run wrote: the board is switched off and on by hand before anything else is done with it (docs/s4_plan.md, section 13, point 7)"
OWNERS = "going on is the owner's to say"


def built_sets(part: int) -> list[dict]:
    return [json.loads(s1a_run.STAGES[name]["expected"].read_text()) for name in NAMES[part]]


def kept_name(name: str) -> str:
    return f"expected_{name}.json"


def sets(root: Path, part: int, built: list[dict]) -> tuple[list[dict], list[str]]:
    """The sets the runs under `root` are held to — the ones kept with them; the build's where none is kept — and why
    they cannot be had."""
    names = NAMES[part]
    kept = [n for n in names if (root / kept_name(n)).exists() or (root / kept_name(n)).is_symlink()]
    if not kept:
        return list(built), ["runs are stored and the sets they were made with are not kept beside them"] if (root / "run00").exists() else []
    if len(kept) != len(built):
        return list(built), [f"{len(kept)} of the {len(built)} sets are kept with the runs, not all"]
    out, problems = [], []
    for name, base in zip(names, built):
        try:
            theirs = json.loads((root / kept_name(name)).read_text())
        except (OSError, ValueError):
            theirs = None
        if not isinstance(theirs, dict) or {n: v for n, v in theirs.items() if n not in IMAGE_WORDS} != {n: v for n, v in base.items() if n not in IMAGE_WORDS}:
            problems.append(f"the set kept with the runs ({kept_name(name)}) is not the set the build writes now, in more than which image it is")
            theirs = base
        out.append(theirs)
    if len({tuple(str(s.get(w)) for w in IMAGE_WORDS) for s in out}) > 1:
        problems.append("the sets kept with the runs do not name one image")
    return out, problems


def bound(rec: dict, d: Path, exp: dict, held: dict) -> list[str]:
    """Why a run's record does not show the run to have been made with what the set declares: for a run that writes,
    what the chain of S4.3 asks; for a run of part 1, which has no write block, the same without one."""
    if exp.get("wblk"):
        return s4_3_chain.bound(rec, d, exp, held)
    problems = s2_3_chain.bound(rec, d, exp, held)
    if problems == ["the run record has no list of steps"] or (problems and problems[0].startswith("the run record does not show one load")):
        return problems
    if (d / "wblk.bin").exists() or any(isinstance(s.get("cmd"), str) and s["cmd"].startswith(f"loady {s1a_run.WBLK_ADDR:08x}") for s in rec["steps"]):
        problems.append("a write block is beside a run that writes nothing, or was sent for it")
    cor1 = rec.get("cor1") if isinstance(rec.get("cor1"), dict) else {}
    if cor1.get("word") != exp["params"][s1a_run.P_COR1]:
        problems.append(f"the run record says the run was given {cor1.get('word')} for COR1; the set in force has {exp['params'][s1a_run.P_COR1]}")
    return problems


def known_of(part: int, k: int, first: Path | None = None) -> dict:
    """What the judge of run k of a part is given. For part 2: what a run of part 1 is given, and from where part 1 is
    stored (`first`) the frames it read with the run's member and what its run 0 read — which is what the run script
    gives a run of part 2, whose part 1 is at DIRS[1]."""
    if part == 1:
        return s1a_run.known_for(NAMES[1][k])
    first = first if first is not None else DIRS[1]
    member = st.of_run(k)[0]
    return dict(s1a_run.known_for(st.set_of(member)), as_loaded_in_part_1=s5_6_judge.stored_as_loaded(first, member), in_run_0_of_part_1=s5_6_judge.found_by_part_1(first))


def read_run(d: Path, part: int, k: int, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan of
    run k of the part (`exp`: its set, with the word for COR1). Everything found wanting is listed in "problems"; the
    run's table is kept under "_table"."""
    stage = NAMES[part][k]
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
    out["result_words"] = len(raw) // 4
    try:
        v = json.loads(json.dumps(s5_6_judge.SETS[stage].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp))))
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
    by_read = bit5.get("by_the_frames_read") or {}
    out.update(member=run.get("member"), dna=run.get("dna"), writes=len(v.get("writes") or []),
               registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               status_bits_other_than_bit_5=sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5}),
               bit_5={"as_said": bit5.get("as_said"), "shown_after": len(bit5.get("shown_after_records") or []), "said_after": len(bit5.get("said_to_show_after_records") or []),
                      "nothing_said_of": len(bit5.get("nothing_said_of_records") or []), "shown_where_nothing_was_said": len(bit5.get("shown_where_nothing_was_said") or []),
                      "shown_where_it_was_said_not_to": bit5.get("shown_where_it_was_said_not_to"), "not_shown_where_it_was_said": bit5.get("not_shown_where_it_was_said"),
                      "still_set_after_clearing": bit5.get("still_set_after_clearing"),
                      "by_the_frames_read": {"records": by_read.get("records"), "not_as_they_say": len(by_read.get("not_as_they_say") or []),
                                             "nothing_said_of": len(by_read.get("nothing_said_of") or [])}})
    if part == 1:
        holds = (v.get("frames") or {}).get("the_luts_hold") or {}
        out.update(the_luts_hold=holds.get("words"), the_member_s=holds.get("the_member_s"), base=v.get("base"))
    else:
        out.update(sites=run.get("sites"), written=run.get("written"), luts=len(table), luts_that_follow=sum(1 for row in table if row.get("follows")),
                   beside_run_0_of_part_1=v.get("beside_run_0_of_part_1"))
    if v["verdict"] == "PASS":
        if out["status_bits_other_than_bit_5"]:
            bad(f"A PASSING RUN, and bit(s) {out['status_bits_other_than_bit_5']} of the status showed in it: outside the error mask, not in the status of "
                f"any clean run so far, and not bit 5 — {OWNERS}")
        if part == 1:
            if run.get("member") != st.MEMBERS[k]:
                bad(f"the result is of the member {run.get('member')}: not the run the chain plans here")
            if not out["the_member_s"] or len(table) != 2 * st.INPUTS or any(row.get("outputs") is None for row in table):
                bad("the LUTs do not hold the member's digit by the table, or a turn of a bit of the register was not read")
        else:
            if run.get("run") != k:
                bad(f"the result is of run {run.get('run')}: not the run the chain plans here")
            if not table or out["luts_that_follow"] != len(table):
                bad(f"{out['luts_that_follow']} of the run's {len(table)} LUTs follow")
            if not bit5.get("as_said"):
                bad(f"A PASSING RUN, and bit 5 of the status is not as it was said beforehand: shown after record(s) {(bit5.get('shown_where_it_was_said_not_to') or [])[:8]} said "
                    f"not to, not shown after {(bit5.get('not_shown_where_it_was_said') or [])[:8]} said to — {OWNERS}")
            if bit5.get("nothing_said_of_records"):
                bad(f"A PASSING RUN, and nothing could be said of bit 5 after {len(bit5['nothing_said_of_records'])} of its records: the map of the check bits has no word for a "
                    f"place of a frame read — {OWNERS}")
            for name, beside in sorted((out["beside_run_0_of_part_1"] or {}).items()):
                if not beside.get("alike"):
                    bad(f"A PASSING RUN, and {name} reads {beside.get('here')}; in run 0 of part 1 it read {beside.get('in_run_0_of_part_1')} — {OWNERS}")
            if sorted(out["beside_run_0_of_part_1"] or {}) != ["COR0", "DNA", "STAT"]:
                bad("the verdict does not set STAT, COR0 and the die's number beside run 0 of part 1")
    out["_table"] = table
    return out


def in_run_0(r: dict) -> dict:
    """STAT, COR0 and the die's number as a run of part 1 read them."""
    return {"STAT": (r.get("registers") or {}).get("STAT"), "COR0": (r.get("registers") or {}).get("COR0"), "DNA": r.get("dna")}


def close(part: int, runs: list[dict]) -> dict:
    """The tables of a part's runs together: whether they are everything the part was to turn, each once."""
    out: dict = {"problems": []}
    if part == 1:
        rows = sorted((r["member"], row["register_bit"], row["from"]) for r in runs for row in r["_table"])
        want = sorted((m, i, start) for m in st.MEMBERS for i in range(st.INPUTS) for start in ("zero", "all ones"))
        out.update(members=len({r["member"] for r in runs}), turns_of_a_bit_of_the_register=len(rows))
        if rows != want:
            out["problems"].append("the tables of the runs together are not every bit of the register turned from both bases in every member, each once")
        return out
    rows = sorted((r["member"], row["lut"]) for r in runs for row in r["_table"])
    out.update(members=len({r["member"] for r in runs}), luts_turned=len(rows), follow=sum(1 for r in runs for row in r["_table"] if row["follows"]),
               writes=sum(r["writes"] for r in runs))
    if rows != sorted((m, x) for m in st.MEMBERS for x in range(st.LUTS)):
        out["problems"].append("the tables of the runs together are not the 64 LUTs in each of the six members, each once")
    if out["follow"] != len(rows):
        out["problems"].append(f"{out['follow']} of {len(rows)} turns follow")
    return out


def assess(root: Path, part: int, built: list[dict], known_for, first: Path | None = None, committed=committed) -> dict:
    """Where the chain of a part stored under `root` stands: every run in order, each with the decision taken after it,
    and then one of — "go on" (with the next run), "complete", "halted" (with the reasons). `known_for(k)`: what the
    judge of run k is given. `first`: for part 2, where part 1 is stored."""
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = [p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name)]
    out: dict = {"step": "s5_6", "part": part, "runs_planned": len(built), "runs": [], "set_aside": [p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name)]}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why), after_a_halt=AFTER_A_HALT); return out

    if part == 2:                                        # part 2 stands on part 1: complete as it is stored, and in git as it stands
        before = part_1_stands(first if first is not None else DIRS[1], committed)
        out["part_1"] = {k: v for k, v in before.items() if k != "_assessed"}
        out["_part_1"] = before.get("_assessed")
        if before["why"]:
            return halted(f"part 1 does not stand: {before['why']}") if names else dict(out, state="go on", next_run=0, held_by_part_1=before["why"])
    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > len(built):
        return halted(f"{len(names)} run directories for {len(built)} runs")
    bases, problems = sets(root, part, built)
    held = declared(root, bases[0])
    if problems or held["problems"]:
        return halted(*problems, *held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    for k, name in enumerate(names):
        held_k = declared(root, bases[k])                # the design is the run's member's: each run is held to its own
        if held_k["problems"]:
            return halted(*[f"{name}: {p}" for p in held_k["problems"]])
        try:
            known = known_for(k)
        except (OSError, ValueError) as e:
            return halted(f"{name}: what its judge is given cannot be had: {e}")
        r = read_run(root / name, part, k, s1a_run.with_cor1(NAMES[part][k], bases[k], known), known, held_k)
        out["runs"].append(r)
        if part == 1 and not r["problems"] and in_run_0(r) != in_run_0(out["runs"][0]):
            for what, value in in_run_0(r).items():
                if value != in_run_0(out["runs"][0])[what]:
                    r["problems"].append(f"A PASSING RUN, and {what} reads {value}; in run 0 it read {in_run_0(out['runs'][0])[what]} — {OWNERS}")
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < len(built) else "complete"
    if len(names) < len(built):
        out.update(state="go on", next_run=len(names))
        return out
    out["closing"] = close(part, out["runs"])
    if out["closing"]["problems"]:
        return halted(*out["closing"]["problems"])
    out["state"] = "complete"
    return out


def brief(a: dict) -> dict:
    """The assessment as it is written beside the runs as chain.json: without the tables, which each run's verdict has."""
    return {**{k: v for k, v in a.items() if not k.startswith("_")}, "runs": [{k: v for k, v in r.items() if k != "_table"} for r in a["runs"]]}


def as_loaded(a: dict) -> dict:
    """What a complete chain of part 1 found, as it is written out, and as part 2 is held to it."""
    return {"schema": "s5_6_as_loaded", "schema_version": 1, "label": "half-open", "design": "s5b",
            "what": "each member of the family s5b as the device has it loaded: what each of the 64 LUTs holds, read out of the frames by S5.2's table, which is the "
                    "member's digit in every one; the outputs with each bit of the address register turned alone, from zero and from all ones; and what STAT, COR0 and "
                    "the die's number read in run 0",
            "not_said": "anything of what hangs on what: that is read from these tables and part 2's together",
            "in_run_0": in_run_0(a["runs"][0]),
            "members": [{"member": r["member"], "dir": r["dir"], "result_sha256": r["result_sha256"], "the_luts_hold": r["the_luts_hold"],
                         "bit_5": r["bit_5"], "register": r["_table"]} for r in a["runs"]]}


def part_1_stands(first: Path, committed=committed) -> dict:
    """Whether part 1 stands as it is stored under `first`: its runs taken again from their raw words, the chain
    complete, what it wrote the same as what it writes now, and the directory in git as it stands."""
    out: dict = {"dir": s5_6_judge.named(first), "why": ""}
    try:
        built = built_sets(1)
        a = assess(first, 1, built, lambda k: known_of(1, k))
    except (OSError, ValueError) as e:
        out["why"] = f"its chain cannot be assessed: {e}"; return out
    out.update(state=a["state"], _assessed=a)
    if a["state"] != "complete":
        out["why"] = f"its chain is {a['state']}" + (f": {a['why'][:2]}" if a.get("why") else f", {len(a['runs'])} of {a['runs_planned']} runs stored")
        return out
    try:
        wrote = json.loads((first / FOUND[1]).read_text())
    except (OSError, ValueError):
        wrote = None
    if wrote != json.loads(json.dumps(as_loaded(a))):
        out["why"] = f"{FOUND[1]} is not what its runs give now"; return out
    out["why"] = committed(first)
    return out


def cost(root: Path, a: dict) -> dict:
    """What the turns cost: the writes, and the time on the board as the driver measured it, where it did."""
    try:
        times = json.loads((root / TIMES).read_text())
    except (OSError, ValueError):
        times = {}
    took = [times[r["dir"]]["seconds"] for r in a["runs"] if isinstance(times.get(r["dir"]), dict) and isinstance(times[r["dir"]].get("seconds"), (int, float))]
    writes, runs = a["closing"]["writes"], len(a["runs"])
    out = {"runs": runs, "writes": writes, "result_words": sum(r["result_words"] for r in a["runs"]),
           "writes_for_one_net_at_every_input_of_every_lut": 2 * len(st.MEMBERS), "writes_for_one_net_at_one_input_number": 2,
           "seconds_on_the_board": round(sum(took), 1) if len(took) == runs else None, "runs_timed": len(took)}
    if len(took) == runs and writes:
        out.update(seconds_a_run=round(sum(took) / runs, 1), seconds_a_write_with_everything_around_it=round(sum(took) / writes, 2),
                   seconds_for_one_net_at_every_input_of_every_lut=round(sum(took) / writes * 2 * len(st.MEMBERS), 1))
    return out


def tables(a1: dict, a2: dict) -> tuple[dict, dict]:
    """The tables the finding is given, from two complete chains: member -> the lines."""
    turned: dict[str, list] = {m: [] for m in st.MEMBERS}
    for r in a2["runs"]:
        turned[r["member"]] += r["_table"]
    return {r["member"]: r["_table"] for r in a1["runs"]}, turned


def graph_of(root: Path, a1: dict, a2: dict) -> dict:
    """What two complete chains found, as it is written out: the graph, where it comes from, and what it cost."""
    found = s5_6_find.graph(*tables(a1, a2), design="s5b")
    return dict(found, dna=a1["runs"][0]["dna"], cost=cost(root, a2),
                runs={"part_1": [{"dir": r["dir"], "member": r["member"], "result_sha256": r["result_sha256"]} for r in a1["runs"]],
                      "part_2": [{"dir": r["dir"], "member": r["member"], "sites": r["sites"], "result_sha256": r["result_sha256"]} for r in a2["runs"]]})


def found(first: Path, second: Path) -> dict:
    """The graph the runs stored under the two directories give: both chains assessed again, and both complete."""
    one = part_1_stands(first, committed=lambda _: "")
    if one["why"]:
        raise ValueError(f"part 1 does not stand: {one['why']}")
    a2 = assess(second, 2, built_sets(2), lambda k: known_of(2, k, first), first, committed=lambda _: "")
    if a2["state"] != "complete":
        raise ValueError(f"the chain of part 2 is {a2['state']}" + (f": {a2['why'][:2]}" if a2.get("why") else ""))
    return graph_of(second, one["_assessed"], a2)


def drive(root: Path, part: int, built: list[dict], known_for, runner, max_new: int | None = None, say=lambda *_: None, committed=committed,
          refuses=lambda k, out: "", first: Path | None = None) -> dict:
    """Go on with a chain until it is complete or halts (or `max_new` runs have been added). `runner(k, out)` makes
    run k and leaves its files in the directory `out`. After every run the whole chain is assessed again from what is
    stored. Until a run may be made the chain is "held", which is not a halt; "blocked" beside it says that a run could
    not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(root, part, built, known_for, first, committed)
        if a["state"] == "complete":
            wrote = as_loaded(a) if part == 1 else graph_of(root, a["_part_1"], a)
            (root / FOUND[part]).write_text(json.dumps(wrote, indent=1) + "\n")
        elif (root / FOUND[part]).exists():              # of an earlier look at these runs, which no longer stands
            (root / FOUND[part]).unlink()
            say(f"{FOUND[part]} taken away: the chain is not complete as it is stored now")
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            if part == 1:
                what = "the LUTs hold the member's digit" if last.get("the_member_s") else "the LUTs do NOT hold the member's digit"
            else:
                what = (f"{last.get('writes', '?')} write(s), {last.get('luts_that_follow', '?')} of {last.get('luts', '?')} LUTs follow, bit 5 "
                        + ("as said" if (last.get("bit_5") or {}).get("as_said") else "NOT as said" if "bit_5" in last else "?"))
            say(f"{last['dir']}: {last.get('member', '?')}: {what} — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        k = a["next_run"]
        out = root / f"run{k:02d}"
        why, blocked = a.get("held_by_part_1", ""), False
        why = why and f"no run of part 2 before part 1 stands: {why}"
        if not why and a["runs"]:
            why = committed(root / "run00")
            why = why and f"no further run before run 0 is committed as it stands: {why}"
        if not why:
            why = ready(root, sets(root, part, built)[0][k]) or refuses(k, out)
            why, blocked = why and f"nothing was sent: {why}", bool(why)
        if not why:
            if not a["runs"]:                            # what every run of this chain is made with, kept with them before the first
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
                for name, base in zip(NAMES[part], built):
                    (root / kept_name(name)).write_text(json.dumps(base, indent=1) + "\n")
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


def refusal(part: int, k: int, out: Path) -> str:
    """What the run script says if it would refuse run k into this directory, from its own dry run, which sends nothing."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", NAMES[part][k], "--out", str(out), "--dry-run"], capture_output=True, text=True)
    return "" if r.returncode == 0 else "the run script refuses the run (" + ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1] + ")"


def timed(root: Path, name: str, began: float, started: str) -> None:
    """Set down how long a run took, beside the runs."""
    try:
        times = json.loads((root / TIMES).read_text())
    except (OSError, ValueError):
        times = {}
    times[name] = {"started": started, "seconds": round(time.monotonic() - began, 1),
                   "what": "from before the reset that precedes the run until the run script ended: loading the design, the run, the result brought back"}
    (root / TIMES).write_text(json.dumps(times, indent=1) + "\n")


def board_runner(root: Path, part: int):
    """One run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(k: int, out: Path) -> None:
        began, started = time.monotonic(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
        came_up_fresh(UB, out.name)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", NAMES[part][k], "--go", "--out", str(out)], capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
        timed(root, out.name, began, started)
    return run


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, choices=(1, 2), required=True)
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    root = a.dir if a.dir is not None else DIRS[a.part]
    try:
        built = built_sets(a.part)
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the step cannot be had: {e}"); return 2
    known = lambda k: known_of(a.part, k)  # noqa: E731
    if a.go:
        state = drive(root, a.part, built, known, board_runner(root, a.part), max_new=a.max_new, say=lambda line: print(line, flush=True),
                      refuses=lambda k, out: refusal(a.part, k, out))
    else:
        state = assess(root, a.part, built, known)
    print(json.dumps({k: v for k, v in brief(state).items() if k != "runs"}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    elif state.get("held_by_part_1"):
        print(f"HELD: no run of part 2 before part 1 stands: {state['held_by_part_1']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    print(f"part {a.part}: {len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
