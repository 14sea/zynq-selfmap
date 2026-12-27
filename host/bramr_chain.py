#!/usr/bin/env python3
"""BRAM.18, the search made again, as a step of the plan: its two runs are taken, not made — docs/bram_plan.md,
sections 60 to 62.

    bramr_chain.py              say where the step stands; touches no serial port, writes nothing
    bramr_chain.py --take       take the two runs, judge them again, and write what the step leaves
    --dir DIR                   another directory than the step's own (evidence/bram_18_17A6)

**This program can send nothing.** It has no runner and opens no serial port. The two runs of the search made again
were made on 2026-12-27 as an experiment outside the plan (evidence/bram_16r_17A6 on the branch exp/bram-gap, which
is not merged), one on the owner's word for each side, before the programs here were built. The step takes them:

**The taking.** Every file of a run as the run script left it — the result, the record, the console's log, the
header, the three lists — byte for byte from the commit of that branch that stored the run as it came, into run00
(the low side) and run01 (the high side); the image the runs were made with; and, under a name of its own, the
verdict the experiment's judge wrote as each run ended. taken.json names for each file where it came from, its
length and its sha256. The step's own sets are kept beside the runs, as a chain keeps the sets its runs were made
with. Nothing is taken into a directory that holds anything.

**What is held of a taken run** is what a chain of the write side holds of a run it made (host/bramp_chain.py): the
record shows the image, the design, the list of reads, the list of accesses, the write block and the word for COR1 of
the step's set; the L2 cache's control word read with bit 0 clear before the start; the prober started, no stop, no
restart; the card's copy verified; the stored result the one whose checksum the board gave; the result judged again
from its raw words (host/bramr_judge.py) and passing; the verdict beside it what the judge says now. And of the
taking: every file is the one taken.json names, and the result is the one this program names by its sha256.

**Two things are other than in a run a chain made, and both are said in the product:**

 1. The record names the stage, and the layout of the result, as the search's set of that side (bram_16_0, bram_16_1):
    the run was made by the run script in the place of that set, with the experiment's set and judge given it. The
    step holds the record to exactly those names.
 2. The verdict the record names is the run script's, by the experiment's judge. The step holds that it is PASS, and
    makes nothing more of it.

**A passing run halts the step** where a write that turns the cell over is not counted; where the answer is not what
was said before the runs were made, of either side; where a reading of the design is not what the frames say; where
bit 5 of the status is not as the map of the check bits says of the frames each record read, or another bit of the
status showed; where STAT or COR0 is not as in run 0, or the die's number is not the read side's.

**What it leaves when it is complete:** places.json — for each side the place, in the form the lists of BRAM.17 and
BRAM.14 read (host/bramp_states.py, places_from)."""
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
import bramp_states as st  # noqa: E402
import bramr_judge  # noqa: E402
import bramr_states as R  # noqa: E402
import s1a_run  # noqa: E402
import status_seen  # noqa: E402
from bramb_chain import committed  # noqa: E402
from bramp_chain import l2_shown  # noqa: E402
from bramw_chain import IMAGE_WORDS, brief  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, crc, declared  # noqa: E402
from s4_3_chain import bound  # noqa: E402

STEP = R.STEP
DIR = st.PLACES.parent                                    # evidence/bram_18_17A6: where the lists of the two steps after the search read the product
PRODUCT = st.PLACES.name
TAKEN_FILE = "taken.json"
BRANCH = "exp/bram-gap"
EXPERIMENT = "evidence/bram_16r_17A6"
FILES = ("result.bin", "run.json", "console.log", "header.bin", "list.bin", "acc.bin", "wblk.bin")   # a run, as the run script left it
THEIR_VERDICT = "verdict_of_the_experiment.json"          # what the experiment's judge wrote as the run ended: verdict.json there
OUR_VERDICT = "verdict.json"                              # what the step's judge says of the result: written here
# the two runs: the commit that stored each as it came, where it lies there, and the result this step takes — and no other
TAKEN = ({"side": "low", "commit": "e9359a6450e3ed0b61c96b63712782dc570f626c", "from": f"{EXPERIMENT}/run_low",
          "result_sha256": "abd91d3a3f790293a48f4abcf853df83dc598684e8552215474f89725d40986e"},
         {"side": "high", "commit": "2e0312644e17a8ad99cd02fd8bead52c5017040a", "from": f"{EXPERIMENT}/run_high",
          "result_sha256": "2415924fcc6eff6a4e432db82b31c92f2bd89b31b2495ffb301d5f04378ca11e"})
MADE_AS = tuple(st.set_name(st.SEARCH, k) for k in range(R.RUNS))     # the stage a run's record names: the search's set, in whose place it was made
HOW = ("the two runs were made on 2026-12-27 as an experiment outside the plan (evidence/bram_16r_17A6 on the branch exp/bram-gap; docs/bram_plan.md, sections 57 to 59), "
       "each on the owner's word, before the programs that judge them here were built; the step takes them as they were stored and makes none (section 60.4). Two things "
       "are other than in a run a chain made: a run's record names the stage and the layout of its result as the search's set of that side, in whose place the run script "
       "made it with the experiment's set and judge; and the verdict the record names is the run script's, by the experiment's judge")
WHAT = ("for a cell of a block RAM on each side of a stretch — two memories whose cells lie one below the other in the same frames, with bits that are no cell between "
        "them (the gap) — which of those bits, sent other than it reads while the cell was turned over by a write through the configuration port, let the cell keep the "
        "write: by the cell's bit as the frame read afterwards, and by the design, which then read that bit of that word through port A and port B, and whose check of "
        "every word of every memory counted the words unlike the content. Every bit of the gap was asked in a write of its own with the same place of the frame after "
        "named, and sent back in the write after it. `place` is that bit where every bit was asked, every write that turned the cell over was made with the gap of both "
        "frames as the read side stored it, and exactly one bit let the cell keep its write; null otherwise")
NOT_SAID = ("what any bit of the gap is; how far a bit reaches beyond the frame written and the frame after, but at the three points of a run where the column is read; "
            "anything of two of them sent other than they read together; anything of a stretch, a frame or a cell the runs did not write — that the same bit serves every "
            "memory on that side is what BRAM.17 and BRAM.14 then ask of 120 memories")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def built_sets() -> list[dict]:
    return [json.loads(s1a_run.STAGES[R.set_name(k)]["expected"].read_text()) for k in range(R.RUNS)]


def kept_name(k: int) -> str:
    return f"expected_{R.set_name(k)}.json"


def sets(root: Path, built: list[dict]) -> tuple[list[dict], list[str]]:
    """The sets the runs under `root` are held to — the ones kept with them — and why they cannot be had."""
    out, problems = [], []
    for k, base in enumerate(built):
        try:
            theirs = json.loads((root / kept_name(k)).read_text())
        except (OSError, ValueError):
            theirs = None
        if theirs is None:
            problems.append(f"the set the step holds the run to is not kept beside the runs ({kept_name(k)})")
            theirs = base
        elif not isinstance(theirs, dict) or {n: v for n, v in theirs.items() if n not in IMAGE_WORDS} != {n: v for n, v in base.items() if n not in IMAGE_WORDS}:
            problems.append(f"the set kept with the runs ({kept_name(k)}) is not the set the build writes now, in more than which image it is")
            theirs = base
        out.append(theirs)
    if len({tuple(str(s.get(w)) for w in IMAGE_WORDS) for s in out}) > 1:
        problems.append("the sets kept with the runs do not name one image")
    return out, problems


# ---------------------------------------------------------------------------------------------- the taking
def git_show(commit: str, path: str) -> bytes:
    """A file as a commit of this repository holds it."""
    r = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True)
    if r.returncode:
        raise ValueError(f"{path} of the commit {commit[:7]} cannot be had from this repository (the branch {BRANCH} is not in it?)")
    return r.stdout


def sources(k: int) -> dict[str, str]:
    """The files of run k as they are named here, each with where it lies in the run's commit."""
    return {**{name: f"{TAKEN[k]['from']}/{name}" for name in FILES}, THEIR_VERDICT: f"{TAKEN[k]['from']}/verdict.json"}


def take(root: Path, built: list[dict], show=None) -> str:
    """The two runs, the image and the sets, written under `root` with taken.json. Why nothing was taken, or "": a
    file that cannot be had, a result that is not the one named here, a directory that holds anything. `show`: what
    gives a file of a commit; the repository, if none is given."""
    show = git_show if show is None else show
    if root.is_symlink() or (root.exists() and (not root.is_dir() or any(root.iterdir()))):
        return f"{s1a_run.named(root) if root.is_relative_to(ROOT) else root} holds something already: nothing is taken into it"
    try:
        got = [{name: show(TAKEN[k]["commit"], where) for name, where in sources(k).items()} for k in range(R.RUNS)]
        images = [show(t["commit"], f"{EXPERIMENT}/{KEPT_IMAGE}") for t in TAKEN]
    except ValueError as e:
        return str(e)
    for k, t in enumerate(TAKEN):
        if sha(got[k]["result.bin"]) != t["result_sha256"]:
            return f"the result of the {t['side']} side in the commit {t['commit'][:7]} is not the one this step takes"
    if len(set(images)) != 1:
        return "the image kept beside the two runs is not one image"
    root.mkdir(parents=True, exist_ok=True)
    (root / KEPT_IMAGE).write_bytes(images[0])
    for k, base in enumerate(built):
        (root / kept_name(k)).write_text(json.dumps(base, indent=1) + "\n")
    runs = []
    for k, t in enumerate(TAKEN):
        d = root / f"run{k:02d}"
        d.mkdir()
        for name, data in got[k].items():
            (d / name).write_bytes(data)
        runs.append({"dir": d.name, "side": t["side"], "commit": t["commit"], "from": t["from"],
                     "files": {name: {"from": where, "bytes": len(got[k][name]), "sha256": sha(got[k][name])} for name, where in sources(k).items()}})
    (root / TAKEN_FILE).write_text(json.dumps({
        "schema": f"bram_{STEP}_taken", "schema_version": 1, "branch": BRANCH, "what": HOW,
        "image": {"file": KEPT_IMAGE, "commit": TAKEN[0]["commit"], "from": f"{EXPERIMENT}/{KEPT_IMAGE}", "bytes": len(images[0]), "sha256": sha(images[0])},
        "runs": runs}, indent=1) + "\n")
    return ""


def taken_stands(root: Path) -> list[str]:
    """Why what lies under `root` is not what was taken: taken.json names the two runs this program names, and every
    file of a run and the image is the one it names — its length and its sha256 — with none beside them but the
    step's own verdict."""
    try:
        said = json.loads((root / TAKEN_FILE).read_text())
    except (OSError, ValueError):
        return [f"{TAKEN_FILE} is not there as a file that can be read: what the runs were taken from is not said"]
    runs = said.get("runs") if isinstance(said, dict) else None
    if not isinstance(runs, list) or said.get("schema") != f"bram_{STEP}_taken" or said.get("branch") != BRANCH:
        return [f"{TAKEN_FILE} is not the record of this step's taking"]
    if [(r.get("dir"), r.get("side"), r.get("commit"), r.get("from")) if isinstance(r, dict) else None for r in runs] != [
            (f"run{k:02d}", t["side"], t["commit"], t["from"]) for k, t in enumerate(TAKEN)]:
        return [f"{TAKEN_FILE} does not name the two runs this step takes, each from the commit that stored it as it came"]
    problems = []

    def held(path: Path, entry, what: str) -> None:
        try:
            data = path.read_bytes()
        except OSError:
            problems.append(f"{what} is not there"); return
        if not isinstance(entry, dict) or (len(data), sha(data)) != (entry.get("bytes"), entry.get("sha256")):
            problems.append(f"{what} is not the file that was taken")

    held(root / KEPT_IMAGE, said.get("image"), f"the image ({KEPT_IMAGE})")
    for k, r in enumerate(runs):
        d = root / r["dir"]
        files = r.get("files") if isinstance(r.get("files"), dict) else {}
        if {name: (x.get("from") if isinstance(x, dict) else None) for name, x in files.items()} != sources(k):
            problems.append(f"{r['dir']}: {TAKEN_FILE} does not name the files of a run, each from its place in the run's commit")
            continue
        for name, entry in files.items():
            held(d / name, entry, f"{r['dir']}/{name}")
        if (files.get("result.bin") or {}).get("sha256") != TAKEN[k]["result_sha256"]:
            problems.append(f"{r['dir']}: the result {TAKEN_FILE} names is not the one this step takes")
        beside = sorted(p.name for p in d.iterdir() if p.name not in files and p.name != OUR_VERDICT) if d.is_dir() else []
        if beside:
            problems.append(f"{r['dir']}: beside the files taken and the step's verdict lies what is neither: {beside}")
    return problems


# ---------------------------------------------------------------------------------------------- a run, and the runs together
def judged(d: Path, k: int, exp: dict, known: dict) -> dict:
    """The stored result of run k judged from its raw words against the step's plan (`exp`: its set, with the word for
    COR1), as plain data."""
    raw = (d / "result.bin").read_bytes()
    return json.loads(json.dumps(bramr_judge.judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), k)))


def read_run(d: Path, k: int, exp: dict, known: dict, held: dict) -> dict:
    """One taken run: what the run script recorded, and the result judged again from its raw words against the plan of
    run k of the step. Everything found wanting is listed in "problems"; the run's table is kept under "_table"."""
    stage = R.set_name(k)
    out: dict = {"dir": d.name, "run": k, "set": stage, "made_as": MADE_AS[k], "problems": []}
    bad = out["problems"].append
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError):
        bad("there is no run record"); return out
    if not isinstance(rec, dict):
        bad("the run record is not a record"); return out
    if rec.get("stage") != MADE_AS[k] or rec.get("result_layout") != MADE_AS[k]:
        bad(f"the run record is of stage {rec.get('stage')} with a result laid out as {rec.get('result_layout')}: a run of this side was made in the place of {MADE_AS[k]}")
    for p in bound(rec, d, exp, held):
        bad(p)
    why = l2_shown(rec)
    if why:
        bad(why)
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
    out["result_sha256"] = sha(raw)
    if out["result_sha256"] != TAKEN[k]["result_sha256"]:
        bad("the stored result is not the one this step takes"); return out
    try:
        v = judged(d, k, exp, known)
    except Exception as e:  # noqa: BLE001 — a stored result the judge cannot read through: the step halts at it and says so
        bad(f"the judge could not judge the stored result: {type(e).__name__}: {e}"); return out
    out["judge"] = v["verdict"]
    if v["verdict"] != "PASS":
        bad(f"the judge says {v['verdict']}: {v['problems'][:3]}")
    try:
        stored = json.loads((d / OUR_VERDICT).read_text())
    except (OSError, ValueError):
        stored = None
    if stored != v:
        bad("the verdict stored beside the result is not what the judge says of the stored result")
    run, table, bit5, pl, found = v.get("run") or {}, v.get("table") or [], v.get("bit_5") or {}, v.get("pl") or {}, v.get("search") or {}
    out.update(written=run.get("written"), lines=len(table), lines_that_hold=sum(1 for row in table if row.get("the_design_agrees")),
               writes=len(table), registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               die=pl.get("die"), an_output_moved_in=pl.get("an_output_moved_in"), search=found or None,
               bit_5={"as_said": bit5.get("as_the_frames_read_say"), "shown_after": len(bit5.get("shown_after_records") or []),
                      "nothing_said_of": len((bit5.get("by_the_frames_read") or {}).get("nothing_said_of") or [])},
               status_bits_other_than_bit_5=sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5}))
    if v["verdict"] == "PASS":
        if (run.get("step"), run.get("run")) != (f"BRAM.{STEP}", k):
            bad(f"the result is of run {run.get('run')} of {run.get('step')}: not the run the step has here")
        if not table or out["lines_that_hold"] != len(table):
            bad(f"A PASSING RUN, and after {len(table) - out['lines_that_hold']} of its {len(table)} writes the design did not read what the frames say")
        if out["status_bits_other_than_bit_5"]:
            bad(f"A PASSING RUN, and bit(s) {out['status_bits_other_than_bit_5']} of the status showed in it: outside the error mask, not in the status of "
                "any clean run so far, and not bit 5")
        if not out["bit_5"]["as_said"]:
            bad("A PASSING RUN, and bit 5 of the status is not as the map of the check bits says of the frames each record read")
        if out["bit_5"]["nothing_said_of"]:
            bad(f"A PASSING RUN, and nothing could be said of bit 5 after {out['bit_5']['nothing_said_of']} of its records: the map of the check bits has no word for a "
                "place of a frame read")
        if not found.get("every_bit_asked_and_counted"):
            bad(f"A PASSING RUN, and not every bit of the gap was asked in a write that counts: asked {found.get('bits_asked')} of {found.get('bits_of_the_gap')}, the "
                f"writes of {found.get('bits_whose_write_is_not_counted')} went out with the gap other than the read side stored it (docs/bram_plan.md, section 57.3)")
        if not found.get("as_said"):
            said = found.get("said_beforehand") or {}
            bad(f"A PASSING RUN, and the search did not find what was said before the runs were made: its answer is other than said in "
                f"{sorted(name for name in said if found.get(name) != said[name])}; a cell kept its write with bit(s) {found.get('kept_with')} of the gap, and said was "
                f"{said.get('kept_with')}")
    out["_table"] = table
    return out


def close(runs: list[dict]) -> dict:
    """The runs together: what each side found, as the product has it."""
    out: dict = {"problems": [], "sides": {}}
    for r in runs:
        found = r.get("search") or {}
        side = found.get("as_a_side_of_the_search_s_product") or {}
        if found.get("side") != R.SIDES[r["run"]] or not found.get("bits_of_the_gap") or not found.get("bits_asked") == found.get("bits_sent_back") == found.get("bits_of_the_gap"):
            out["problems"].append(f"{r['dir']}: the run did not ask every bit of the gap of the {R.SIDES[r['run']]} side and send it back")
            continue
        out["sides"][found["side"]] = {"place": side.get("place"), "kept_with": found["kept_with"], "bits_of_the_gap": found["bits_of_the_gap"],
                                      "bits_of_the_gap_that_read_one": side.get("bits_of_the_gap_that_read_one"), "said_beforehand": found["said_beforehand"],
                                      "as_said": found["as_said"], "the_cell_stands_turned_over_at_the_end": found["the_cell_stands_turned_over_at_the_end"],
                                      "every_write_that_turned_the_cell_over_counted": found["every_bit_asked_and_counted"],
                                      "bits_that_keep_what_they_are_sent": found["bits_that_keep_what_they_are_sent"],
                                      "bits_that_show_in_the_frame_after": found["bits_that_show_in_the_frame_after"]}
    if not out["problems"] and sorted(out["sides"]) != sorted(R.SIDES):
        out["problems"].append(f"the runs gave an answer for {sorted(out['sides'])}, not for each side once")
    return out


def assess(root: Path, built: list[dict], known: dict) -> dict:
    """Where the step stored under `root` stands: "go on" where nothing is taken yet, "complete", or "halted" with the
    reasons. Each run is judged again from its raw words."""
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = [p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name)]
    out: dict = {"step": f"bram_{STEP}", "runs_planned": R.RUNS, "runs": [], "set_aside": [p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name)]}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why)); return out

    if not there:
        out.update(state="go on", next="the two runs are to be taken (--take)")
        return out
    if names != [f"run{k:02d}" for k in range(R.RUNS)] or any(p.name not in names for p in there if RUN_DIR.match(p.name)):
        return halted(f"the run directories are not run00 and run01, each a directory: {[p.name for p in there if RUN_DIR.match(p.name)]}")
    problems = taken_stands(root)
    if problems:
        return halted(*problems)
    bases, problems = sets(root, built)
    held = declared(root, bases[0])
    if problems or held["problems"]:
        return halted(*problems, *held["problems"])
    out["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    for k, name in enumerate(names):
        r = read_run(root / name, k, s1a_run.with_cor1(R.set_name(k), bases[k], known), known, held)
        out["runs"].append(r)
        first = out["runs"][0]["registers"] if "registers" in out["runs"][0] else {}
        passed = not r["problems"]
        for reg in ("STAT", "COR0"):
            if passed and r["registers"].get(reg) != first.get(reg):
                r["problems"].append(f"A PASSING RUN, and {reg} reads {r['registers'].get(reg)}; in run 0 it read {first.get(reg)}")
        of_the_table = (known.get("as_stored") or {}).get("die")       # the table and the frames a write goes by are one die's
        if passed and r.get("die") != of_the_table:
            r["problems"].append(f"A PASSING RUN, and the die's number reads {r.get('die')}; the stored runs of the read side, whose table and frames this step goes by, "
                                 f"name {of_the_table}")
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{name}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < R.RUNS else "complete"
    out["closing"] = close(out["runs"])
    if out["closing"]["problems"]:
        return halted(*out["closing"]["problems"])
    out["state"] = "complete"
    return out


def product(a: dict, known: dict) -> dict:
    """What the complete step found, as it is written out. Half-open (proposal.md, section 3): which memory a cell is
    of is what our own design put there."""
    return {"schema": st.PLACES_SCHEMA, "schema_version": 1, "label": "half-open", "design": known.get("name"), "content": st.CONTENT[st.SEARCH], "what": WHAT,
            "not_said": NOT_SAID, "how_the_runs_were_made": HOW, "sides": a["closing"]["sides"],
            "runs": [{"dir": r["dir"], "set": r["set"], "made_as": r["made_as"], "taken_from": {"branch": BRANCH, "commit": TAKEN[r["run"]]["commit"], "directory": TAKEN[r["run"]]["from"]},
                      "written": r["written"], "result_sha256": r["result_sha256"]} for r in a["runs"]],
            "entries": [dict(row, run=r["dir"], side=R.SIDES[r["run"]]) for r in a["runs"] for row in r["_table"]]}


def stands(root: Path, a: dict, known: dict, committed=committed) -> str:
    """Why BRAM.17 and BRAM.14 may not be run on what is stored of this step, or "": complete when taken again, its
    product the file its stored runs give, and the directory in git as it stands."""
    if a["state"] != "complete":
        return f"BRAM.{STEP} is {a['state']}, not complete, when its stored runs are taken again" + (f": {a['why'][0]}" if a.get("why") else "")
    try:
        stored = json.loads((root / PRODUCT).read_text())
    except (OSError, ValueError):
        return f"{PRODUCT} of BRAM.{STEP} is not there as a file that can be read"
    if stored != json.loads(json.dumps(product(a, known))):
        return f"{PRODUCT} of BRAM.{STEP} is not what its stored runs give when they are taken again"
    return committed(root)


def stands_now(root: Path = DIR, committed=committed) -> str:
    """`stands`, of what is stored now: asked by the chains of the two steps after the search before a run is sent."""
    known = s1a_run.known_for(R.set_name(0))
    return stands(root, assess(root, built_sets(), known), known, committed)


def leave(root: Path, built: list[dict], known: dict, say=lambda *_: None) -> dict:
    """What the step leaves beside the runs taken: its verdict of each result that has none yet; where the step is then
    complete, the product; and chain.json. A product that the stored runs no longer give is taken away."""
    for k in range(R.RUNS):
        d = root / f"run{k:02d}"
        if (d / "result.bin").is_file() and not (d / OUR_VERDICT).exists():
            (d / OUR_VERDICT).write_text(json.dumps(judged(d, k, s1a_run.with_cor1(R.set_name(k), built[k], known), known), indent=1) + "\n")
    a = assess(root, built, known)
    if a["state"] == "complete":
        (root / PRODUCT).write_text(json.dumps(product(a, known), indent=1) + "\n")
    elif (root / PRODUCT).exists():
        (root / PRODUCT).unlink()
        say(f"{PRODUCT} taken away: the step is not complete as it is stored now")
    (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
    for r in a["runs"]:
        found = r.get("search") or {}
        say(f"{r['dir']}: {r.get('writes', '?')} write(s), after {r.get('lines_that_hold', '?')} of them the design read what the frames say, bit 5 "
            + ("as said" if (r.get("bit_5") or {}).get("as_said") else "NOT as said" if "bit_5" in r else "?")
            + (f", the {found.get('side')} side: a cell kept its write with bit(s) {found.get('kept_with')} of the gap" if found else "") + f" — {r.get('decision', 'halt')}")
    return a


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--take", action="store_true", help="take the two runs from the commits that stored them, judge them again, and write what the step leaves")
    a = ap.parse_args()
    root = a.dir or DIR
    try:
        built, known = built_sets(), s1a_run.known_for(R.set_name(0))
        s1a_run.with_cor1(R.set_name(0), built[0], known)               # what every run's set is given: asked here, where it can be refused in words
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the step cannot be had: {e}"); return 2
    if a.take:
        why = take(root, built)
        if why:
            print(f"HELD: nothing was taken: {why}"); return 1
        state = leave(root, built, known, say=lambda line: print(line, flush=True))
    else:
        state = assess(root, built, known)
    print(json.dumps({k: v for k, v in brief(state).items() if k not in ("runs", "made_with")}, indent=1))
    if state["state"] == "halted":
        print("HALTED — nothing is taken again and nothing is changed by hand: what is stored is the record, and what follows is the owner's to say")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the step: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") else 1


if __name__ == "__main__":
    sys.exit(main())
