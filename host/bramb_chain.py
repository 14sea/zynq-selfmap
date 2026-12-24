#!/usr/bin/env python3
"""BRAM.6 to BRAM.10 as six chains of runs — docs/bram_plan.md, sections 23 to 25 — and a seventh, BRAM.9e (section 30).

    bramb_chain.py STEP               say where the chain of that step stands; touches no serial port, writes nothing
    bramb_chain.py STEP --go          go on with it on the board, run after run, until it is complete, held or halted
    bramb_chain.py STEP --go --max-new N        and add at most N runs

STEP is 6, 7, 8, 9, 9s, 10 or 9e; `--dir DIR` names another directory than the step's own.

    6     evidence/bram_6_17A6    as loaded, zero and one, all of block type 1: three runs. Writes candidates.json: the
                                  candidates, and how they lie on the places of the table of BRAM.2
    7     evidence/bram_7_17A6    d0 to d21, and w1 and w2, over the frames with candidates. Writes table.json, table.bin
    8     evidence/bram_8_17A6    w19, all of block type 1: three runs. Writes confirmed.json: the table held to it and
                                  to the frames as loaded, and the cells of bram_a and of bram_b put on one another
    9     evidence/bram_9_17A6    w3, the reads of one part alone: three runs. Writes outputs.json
    9s    evidence/bram_9s_17A6   w3 while the design reads its memories, with the log: one run. Writes in_use.json
    10    evidence/bram_10_17A6   words the host writes over zero, over the frames with candidates. Its words are in
                                  q.json there before its first run (host/bramb_q.py --write). Writes bit_5.json
    9e    evidence/bram_9e_17A6   w3, as step 9: its first part less the last read, that read alone, its second part less
                                  the last read — three runs, made after step 10. Writes last_read.json

These are the chains of host/bram_chain.py made again for the design bram_b; what there is of a chain that is of no
design — the sets kept with the runs, the image, what a run record must show — is taken from there and from the
chains before it. The state of a chain is its stored runs and nothing else; each run is judged again from its raw
words against the plan of that run before it is relied on.

**What stands between the runs.**

  * The first run of step 6 is made alone: no second before it is committed to git as it stands.
  * A run of a step is made only where every step before it, in the order above, is complete when its stored runs
    are taken again, its product is what they give, and its directory is committed.
  * The words of step 10 and what the map of S5 says of every read of them are in git before its first run — the
    one file q.json, which holds both; not the directory, where the chain writes its own state (chain.json) before
    it asks — and they are what the stored runs of steps 6 and 7 give when they are made again.
  * Looking at a chain asks git nothing: a copy of the tree without its repository can be looked at.
  * Every run must read CTL0 as the runs of S2.2 did, and all runs name one die.
  * The sets are kept with the runs, and the image, as in the chains of bram_a.

**What halts a chain**, beside a run that is not as planned (and a memory that is not what it was after its frames
were read is one such, an answer of the device): in step 6, candidates that are not the places of the table of
BRAM.2 — more, fewer, or inverted otherwise (section 23, outcome 2); in step 7, a candidate that spells the number of
no cell, a cell spelled by none or by several (outcome 4), or a cell that does not read under w1 or w2 as the table
says; in step 8, a cell that does not read as the table says, under w19 or as loaded; in step 10, a cell that does
not read in the frames what the host wrote. **Nothing else halts**: an output that moved, what the log holds, what
the design counted while in use, after which reads bit 5 showed and whether the map said so — each is a result, and
what was said of it beforehand is a guess the product sets beside it. Step 9e is of that kind whole: it asks whether an
output moves because a read goes on into the frame after its last, and either answer is its result.

Nothing is run again. No database is read and nothing is graded; the prediction is not read here."""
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
import bram_chain as cha  # noqa: E402
import bram_decode as dea  # noqa: E402
import bram_judge  # noqa: E402
import bram_states as sta  # noqa: E402
import bramb_decode as dec  # noqa: E402
import bramb_judge  # noqa: E402
import bramb_q as bq  # noqa: E402
import bramb_states as st  # noqa: E402
import s1a_run  # noqa: E402
from bram_chain import IMAGE_WORDS, TABLE_FILE, arguments, board_runner, brief, kept_name, refusal, sets, together  # noqa: E402,F401
from s2_2_chain import KEPT_IMAGE, RUN_DIR, crc, declared, ready  # noqa: E402
from s2_2_chain import committed as directory_committed  # noqa: E402
from s2_3_chain import bound  # noqa: E402

SWEEP = st.SWEEP
EDGE = st.EDGE
ORDER = st.PLANS                                                 # (6, 7, 8, 9, 9s, 10, 9e): a step is made over all before it
DIRS = {6: st.CANDIDATES.parent, 7: ROOT / "evidence" / "bram_7_17A6", 8: ROOT / "evidence" / "bram_8_17A6", 9: ROOT / "evidence" / "bram_9_17A6",
        SWEEP: ROOT / "evidence" / "bram_9s_17A6", 10: st.Q.parent, EDGE: ROOT / "evidence" / "bram_9e_17A6"}
PRODUCT = {6: st.CANDIDATES.name, 7: "table.json", 8: "confirmed.json", 9: "outputs.json", SWEEP: "in_use.json", 10: "bit_5.json",
           EDGE: "last_read.json"}
TABLE_OF_BRAM_A = cha.DIRS[2]                                    # evidence/bram_2_17A6: table.json and table.bin, as they are committed
LISTED = dec.LISTED


def file_committed(path: Path) -> str:
    """Why this one file is not in git as it stands: "" if the last commit holds it, a plain file, with the bytes it
    has now. As the directories are held (host/s2_2_chain.py): the file is hashed here and held to the commit's own
    tree; what git's index says of it is not asked."""
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(path.parent), *args], capture_output=True, text=True)
    try:
        if path.is_symlink() or not path.is_file():
            return f"{path.name} is not there as a plain file"
        if git("rev-parse", "--show-toplevel").returncode:
            return f"{path.name} is not in a git repository"
        tree = git("ls-tree", "-z", "HEAD", "--", path.name)
        entries = [entry.split("\t", 1)[0].split() for entry in tree.stdout.split("\0") if entry] if not tree.returncode else []
        if len(entries) != 1 or entries[0][0] not in ("100644", "100755"):
            return f"{path.name} is not in the last commit as a plain file"
        hashed = git("hash-object", "--no-filters", "--", str(path.resolve()))
        if hashed.returncode or hashed.stdout.strip() != entries[0][2]:
            return f"{path.name} is not in the last commit as it stands"
        return ""
    except OSError as e:
        return f"git could not be asked about {path.name}: {e}"


def committed(path: Path) -> str:
    """Why `path` is not in git as it stands: of a file, that file alone; of anything else, the directory whole, as
    the chains before these hold one — the last commit holds exactly the files under it, each with its bytes."""
    return file_committed(path) if path.is_file() else directory_committed(path)
IN_USE = f"{st.PARTS}, in use"                                   # the name of the one state of step 9s
M32 = (1 << 32) - 1
STEP_ARG = {st.NAME[s]: s for s in ORDER}


def cells_of(known: dict) -> int:
    return dec.cells_of(known)


def addresses(known: dict) -> dict[int, tuple]:
    """Every address of block type 1 in the census, with its column: (half, row, column)."""
    return {int(e["far"], 16): (e["half"], e["row"], e["column"]) for e in known["census"]["entries"] if e["block_type"] == st.BLOCK_TYPE}


def runs_of(step: int, known: dict) -> list[str]:
    """The runs of a step in order, each by the name of its set."""
    n = len(st.runs(step, known, known["census"], known.get("candidates")))
    if n > st.RUNS_MAX[step]:
        raise ValueError(f"BRAM.{st.NAME[step]} would be {n} runs; the run script has sets for {st.RUNS_MAX[step]}")
    return [st.set_of(step, k) for k in range(n)]


def built_sets(step: int) -> dict[str, dict]:
    """The sets of a step as the build writes them, one for each run it may have."""
    return {name: json.loads(s1a_run.STAGES[name]["expected"].read_text()) for name, (s, _) in st.SETS.items() if s == step}


def read_run(d: Path, name: str, exp: dict, known: dict, held: dict) -> dict:
    """One stored run: what the run script recorded, and the result judged again from its raw words against the plan
    of that run (`exp`: its set with the plan's lists). Everything found wanting is listed in "problems"; the frames
    of a run with none are under "_frames", a state an entry, and what the judge found of the memories under "memory"."""
    layout = bramb_judge.SETS[name]
    out: dict = {"dir": d.name, "set": name, "kind": layout.KIND, "problems": []}
    bad = out["problems"].append
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError):
        bad("there is no run record"); return out
    if not isinstance(rec, dict):
        bad("the run record is not a record"); return out
    if rec.get("stage") != name:
        bad(f"the run record is of stage {rec.get('stage')}, not {name}")
    plan = rec.get("plan") if isinstance(rec.get("plan"), dict) else {}
    if (plan.get("kind"), plan.get("share")) != (layout.KIND, None):
        bad(f"the run is {plan.get('kind')}, share {plan.get('share')}; the chain plans {layout.KIND} for it")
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
    words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
    v = json.loads(json.dumps(layout.judge(words, known, s1a_run.planned_words(exp))))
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
    if v["verdict"] == "PASS" and run.get("kind") != layout.KIND:
        bad(f"the result is of {run.get('kind')}: not the run the chain plans here")
    out.update(states=run.get("states"), part=run.get("part"), reads=exp["plan"]["reads"], frames=v.get("frames_read"), first=exp["plan"]["first"], last=exp["plan"]["last"],
               ctl0=(v.get("registers", {}).get("CTL0", {}) or {}).get("value"), die=(v.get("pl") or {}).get("die"), memory=v.get("memory"))
    if not out["problems"] and out["ctl0"] != known.get("ctl0_in_s2_2"):
        bad(f"CTL0 read {out['ctl0']} in this run and {known.get('ctl0_in_s2_2')} in the runs of S2.2")
    if not out["problems"]:
        out["_frames"] = bram_judge.frames(words)
        if len(out["_frames"]) != len(out["states"] or []):
            bad("the result has not a state's frames for each state of the run")
        else:
            out["bit_5_shown_after_reads"] = {s: sum(f["bit_5"].values()) for s, f in zip(out["states"], out["_frames"])}
    return out


# ---------------------------------------------------------------------------------------------- what a step makes of its runs
def close_6(frames: dict, known: dict) -> dict:
    """What the three states together say: the candidates, by frame and by column of the census, held to the places
    of the table of BRAM.2; what else the frames hold; and how many runs step 7 would be."""
    where = addresses(known)
    problems: list[str] = []
    for m in (st.AS_LOADED,) + st.UNIFORM:
        if set(frames.get(m, {})) != set(where):
            problems.append(f"under {m} {len(frames.get(m, {}))} addresses were read; block type {st.BLOCK_TYPE} has {len(where)} in the census")
    if problems:
        return {"problems": problems}
    found = dec.candidates(frames["zero"], frames["one"])
    n, inverted = dec.count(found)
    cells = cells_of(known)
    held = dec.against(found, dec.found_of(known["bram_a"]["table"]))
    by_column: dict[tuple, int] = {}
    for far, (m, _) in found.items():
        by_column[where[far]] = by_column.get(where[far], 0) + m.bit_count()
    if not n:
        problems.append("nothing follows the content of the memories")
    if held["the_same"]:
        outcome = f"1: the {n} candidates are the places of the table of BRAM.2, none more, none fewer, none inverted otherwise"
    else:
        outcome = (f"2: other places, or fewer: {held['candidates_that_are_no_place']} candidate(s) are no place of the table of BRAM.2, "
                   f"{held['places_that_are_no_candidate']} place(s) of it are no candidate, {held['inverted_in_one_and_not_the_other']} read inverted in one and not the other")
        problems.append("the candidates are not the places of the table of BRAM.2 — " + outcome[3:])
    with_them = {"frames_with_candidates": {f"{far:#010x}": m.bit_count() for far, (m, _) in sorted(found.items())}}
    runs_7 = None
    if n:
        try:
            runs_7 = len(runs_of(7, dict(known, candidates=with_them)))
        except ValueError as e:
            problems.append(f"step 7 cannot be planned over the frames with candidates: {e}")
    return {"problems": problems, "outcome": outcome, "candidates": n, "candidates_inverted": inverted, "cells_in_the_design": cells,
            "frames_read": len(where), "runs_of_step_7": runs_7, "held_to_the_table_of_bram_a": held, **with_them,
            "columns": [{"half": c[0], "row": c[1], "column": c[2], "candidates": k} for c, k in sorted(by_column.items())],
            "what_else_the_frames_hold": dec.others(found, {m: frames[m] for m in (st.AS_LOADED,) + st.UNIFORM}), "_found": found, "_as_loaded": frames[st.AS_LOADED],
            "_zero": frames["zero"]}


def close_7(frames: dict, found: dict, known: dict) -> dict:
    """What the digits say of the candidates: the table, or which cells have none; and the table held to the two
    contents of words that fill the last run."""
    x = dec.table(known, found, frames)
    problems: list[str] = []
    if x["spelled_no_cell"]:
        problems.append(f"{x['spelled_no_cell']} candidate(s) spell the number of no cell, the first {x['spelled_no_cell_first'][0]}")
    if x["without"]:
        problems.append(f"{x['without']} cell(s) are spelled by no candidate, the first {x['without_first'][:4]}")
    if x["several"]:
        problems.append(f"{x['several']} cell(s) are spelled by more than one candidate, the first {x['several_first'][0]['cell']}")
    beside = {}
    if not problems:
        for m in st.BESIDE:
            beside[m] = dec.held_to(known, x["table"], frames.get(m, {}), m)
            if not beside[m]["holds"]:
                problems.append(f"under {m} {beside[m]['wrong']} cell(s) do not read as the table says, {beside[m]['not_read']} were not read, of {beside[m]['cells']} "
                                f"with a place: {(beside[m]['wrong_first'] + beside[m]['not_read_first'])[:LISTED]}")
    return {"problems": problems, "outcome": (f"3: every candidate spells the number of a cell and every one of the {x['cells']} cells is spelled once" if not problems
                                              else "4: not every cell has one place, or the table does not hold under the words beside it"),
            **{k: x[k] for k in ("candidates", "cells", "cells_with_one_place", "cells_inverted", "spelled_no_cell", "spelled_no_cell_first", "without", "without_first",
                                 "several", "several_first")},
            "held_to_the_words_beside_the_digits": beside, "what_else_the_frames_hold": dec.others(found, frames), "_table": x["table"]}


def close_8(frames: dict, table, as_loaded: dict, known: dict) -> dict:
    """The table held to w19, all of block type 1 read, and to the frames step 6 stored as loaded; and the cells of
    the two designs put on one another."""
    whole, where = frames.get(st.CONFIRMS, {}), addresses(known)
    problems = [] if set(whole) == set(where) else [f"{len(whole)} addresses were read; block type {st.BLOCK_TYPE} has {len(where)} in the census"]
    c = dec.confirmed(known, table, whole, st.CONFIRMS)
    loaded = dec.confirmed(known, table, as_loaded, st.LOADED_WITH)
    for what, x in ((f"under {st.CONFIRMS}", c), ("as loaded", loaded)):
        if not x["holds"]:
            problems.append(f"{what} {x['wrong']} cell(s) do not read as the table says, {x['not_read']} were not read, of {x['cells']} with a place: "
                            f"{(x['wrong_first'] + x['not_read_first'])[:LISTED]}")
    return {"problems": problems, "outcome": f"all {cells_of(known)} cells read as the table says, under {st.CONFIRMS} and as loaded" if not problems
            else "a contradiction to the table", "confirmed": c, "as_loaded": loaded,
            "the_two_designs_on_one_another": dec.halves(known, table, known["bram_a"]["design"], known["bram_a"]["table"])}


def frames_by_half(known: dict, table) -> list[set]:
    """For each half, the frames its cells lie in."""
    a_half = known["ram"]["words"] * known["ram"]["width"]
    out: list[set] = [set() for _ in known["ram"]["halves"]]
    for i, p in enumerate(table):
        if p != dec.NO_PLACE:
            out[i // a_half].add(p >> 13)
    return out


def holders(known: dict, table, content, half: int, word: int) -> tuple[list[int], set]:
    """The addresses of a half that hold a word under a content, and the frames the cells of those addresses lie in."""
    words, width = known["ram"]["words"], known["ram"]["width"]
    at = [a for a in range(words) if content[half * words + a] == word]
    lie = {table[(half * words + a) * width + b] >> 13 for a in at for b in range(width) if table[(half * words + a) * width + b] != dec.NO_PLACE}
    return at, lie


def close_9(runs: list[dict], table, known: dict) -> dict:
    """Which outputs moved while the frames of one part alone were read, and what the log says each showed — part by
    part, and beside it what was said beforehand (section 23, "The outputs"): guesses, of which none halts."""
    content, of_half = st.words_of(known, st.PARTS), frames_by_half(known, table)
    parts = []
    for r in runs:
        read = {far + j for far, n in r["_reads"] for j in range(n)}
        there = {h for h, fs in enumerate(of_half) if fs & read}
        s = r["memory"]["states"][0]
        o = s["outputs"]
        moved = set(o["moved_a"]) | set(o["moved_b"])
        before, after = (int(x, 16) for x in s["counter"])
        span = (after - before) & M32
        log, own = [], []
        for e in o["log"]:
            item = {k: e[k] for k in ("entry", "counter", "half", "port_a", "port_b", "shown_a", "shown_b")}
            item["of_the_time_between_the_counter_s_two_readings"] = round(((int(e["counter"], 16) - before) & M32) / span, 4)
            if e["port_a"]:
                at, lie = holders(known, table, content, e["half"], int(e["shown_a"], 16))
                item.update(addresses_of_the_half_that_hold_what_port_a_showed=len(at), the_first=at[:LISTED], a_cell_of_theirs_lies_in_a_frame_read=bool(lie & read),
                            reads_that_deliver_a_cell_of_theirs=[k for k, (far, n) in enumerate(r["_reads"]) if lie & set(range(far, far + n))][:LISTED])
                own.append(item["a_cell_of_theirs_lies_in_a_frame_read"])
            log.append(item)
        parts.append({"run": r["dir"], "part": r["part"], "reads": len(r["_reads"]), "frames": len(read), "halves_with_a_cell_in_a_frame_read": len(there),
                      "events": o["events"], "halves_whose_output_moved": {"A": sorted(o["moved_a"]), "B": sorted(o["moved_b"])},
                      "moved_with_no_cell_in_a_frame_read": sorted(moved - there), "had_a_cell_in_a_frame_read_and_did_not_move": len(there - moved),
                      "logged": o["logged"], "log": log, "_own": own})
    own = [x for p in parts for x in p.pop("_own")]
    said = {"the outputs that move are those of the memories whose frames are read, and of no other": not any(p["moved_with_no_cell_in_a_frame_read"] for p in parts),
            "reads of columns without memories and of block type 0 move none":
                not any(p["halves_whose_output_moved"]["A"] or p["halves_whose_output_moved"]["B"] for p in parts if not p["halves_with_a_cell_in_a_frame_read"]),
            "what a moved output shows is a word of its own memory whose cells lie in a frame of that read": all(own) if own else None}
    return {"problems": [], "outcome": "; ".join(f"{p['part']}: {len(p['halves_whose_output_moved']['A'])} output(s) of port A moved and "
                                                 f"{len(p['halves_whose_output_moved']['B'])} of port B" for p in parts),
            "parts": parts, "said_beforehand_and_whether_it_held": said}


def close_9e(runs: list[dict], table, known: dict) -> dict:
    """Whether an output moves because a read goes on into the frame after its last (section 30). Part by part: the
    halves with a cell in a frame that was read; the halves with none there and one in a frame that follows the last
    frame of a read, in the census's order, and was not read itself; and the halves whose output moved. Of a word
    port A showed the log says, as that of step 9, which addresses of the half hold it, and whether a cell of theirs
    lies in a frame read or in such a frame after. What was said beforehand is the one guess, of each part, and
    halts nothing."""
    content, of_half = st.words_of(known, st.PARTS), frames_by_half(known, table)
    order = [int(e["far"], 16) for e in known["census"]["entries"]]
    after = dict(zip(order, order[1:]))
    parts = []
    for r in runs:
        read = {far + j for far, n in r["_reads"] for j in range(n)}
        beyond = {after[far + n - 1] for far, n in r["_reads"] if far + n - 1 in after} - read
        there = {h for h, fs in enumerate(of_half) if fs & read}
        next_to = {h for h, fs in enumerate(of_half) if fs & beyond} - there
        s = r["memory"]["states"][0]
        o = s["outputs"]
        a, b = set(o["moved_a"]), set(o["moved_b"])
        before, then = (int(x, 16) for x in s["counter"])
        span = (then - before) & M32
        log = [dict({k: e[k] for k in ("entry", "counter", "half", "port_a", "port_b", "shown_a", "shown_b")},
                    of_the_time_between_the_counter_s_two_readings=round(((int(e["counter"], 16) - before) & M32) / span, 4)) for e in o["log"]]
        for item in log:                                    # of a word port A showed: where in its memory it is, and in which frames those cells lie
            if item["port_a"]:
                at, lie = holders(known, table, content, item["half"], int(item["shown_a"], 16))
                item.update(addresses_of_the_half_that_hold_what_port_a_showed=len(at), the_first=at[:LISTED], a_cell_of_theirs_lies_in_a_frame_read=bool(lie & read),
                            a_cell_of_theirs_lies_in_a_frame_after=bool(lie & beyond))
        parts.append({"run": r["dir"], "part": r["part"], "reads": len(r["_reads"]), "frames": len(read), "first": r["first"], "last": r["last"],
                      "frames_after_the_last_frame_of_a_read_that_were_not_read": [f"{far:#010x}" for far in sorted(beyond)],
                      "halves_with_a_cell_in_a_frame_read": sorted(there), "halves_with_a_cell_in_a_frame_after_and_in_none_read": sorted(next_to),
                      "events": o["events"], "halves_whose_output_moved": {"A": sorted(a), "B": sorted(b)},
                      "moved_with_no_cell_in_a_frame_read_or_after": sorted((a | b) - there - next_to),
                      "port_a_did_not_move": {"with_a_cell_in_a_frame_read": sorted(there - a), "with_a_cell_in_a_frame_after": sorted(next_to - a)},
                      "logged": o["logged"], "log": log, "_holds": a == there | next_to and b <= a})
    said = {f"{p['part']}: the outputs of port A that moved are those of the memories with a cell in a frame read or in the frame after the last "
            "frame of a read, and those of port B that moved are among them": p.pop("_holds") for p in parts}
    return {"problems": [], "outcome": "; ".join(f"{p['part']}: {len(p['halves_whose_output_moved']['A'])} output(s) of port A moved and "
                                                 f"{len(p['halves_whose_output_moved']['B'])} of port B" for p in parts),
            "parts": parts, "said_beforehand_and_whether_it_held": said}


def close_9s(frames: dict, table, runs: list[dict], known: dict) -> dict:
    """What the design counted while its memories were read, what its log holds of the words it found unlike, and the
    frames of that time held to the table."""
    during = frames.get(IN_USE, {})
    content = st.words_of(known, st.PARTS)
    words = known["ram"]["words"]
    held = dec.held_to(known, table, during, st.PARTS)
    seen = [(r["memory"] or {}).get("in_use") or {} for r in runs]
    unlike = sum(x.get("found_unlike") or 0 for x in seen)
    log, own, lying = [], [], []
    for r in runs:
        for e in r["memory"]["states"][0]["outputs"]["log"]:
            got = int(e["shown_a"], 16)
            at, lie = holders(known, table, content, e["half"], got)
            log.append({"run": r["dir"], "entry": e["entry"], "counter": e["counter"], "half": e["half"], "address_asked": e["address"],
                        "word_of_the_content_there": f"{content[e['half'] * words + e['address']]:#07x}", "word_got": e["shown_a"],
                        "addresses_of_the_half_that_hold_the_word_got": len(at), "the_first": at[:LISTED], "a_cell_of_theirs_lies_in_a_frame_read": bool(lie & set(during))})
            own.append(bool(at)); lying.append(bool(lie & set(during)))
    return {"problems": [], "outcome": ("nothing differs: a design that reads its block RAM was not disturbed by this readback" if not unlike
                                        else f"the design found {unlike} word(s) unlike the content while the frames were read"),
            "passes_of_the_design_over_its_memories": sum(x.get("passes") or 0 for x in seen), "words_the_design_found_unlike": unlike,
            "the_memories_held_the_content_afterwards": all(x.get("what_the_memories_hold_afterwards_is_the_content") for x in seen),
            "by_run": {r["dir"]: x for r, x in zip(runs, seen)}, "log": log,
            "said_beforehand_and_whether_it_held": {"a word the sweep finds unlike is a word of the same memory": all(own) if own else None,
                                                    "and one whose cells lie in a frame that was read": all(lying) if lying else None},
            "frames_held_to_the_table": held}


def close_10(frames: dict, runs: list[dict], table, known: dict) -> dict:
    """After which reads bit 5 showed, state by state, beside what the words' file says the map of S5 says; and the
    frames held to the table with the host's words in the memories."""
    q, ram = known["candidates"], known["ram"]
    first, more = st.puts_of(q, known)
    zero = (0,) * (len(ram["halves"]) * ram["words"])
    with_cells = set(q["frames_with_candidates"])
    problems: list[str] = []
    states = {}
    for name, puts in zip(bq.STATES, (first, first + more, [])):
        shown: dict[int, bool] = {}
        for r in runs:
            shown.update(r["_frames"][r["states"].index(name)]["bit_5"])
        said = q["predicted"][name]
        after, unsaid = {int(f, 16) for f in said["shows_after"]}, {int(f, 16) for f in said["the_map_does_not_say"]}
        otherwise = sorted(far for far, s in shown.items() if far not in unsaid and s != (far in after))
        held = dec.held_to(known, table, frames.get(name, {}), name, every=st.with_puts(known, zero, puts))
        if not held["holds"]:
            problems.append(f"under {name} {held['wrong']} cell(s) do not read in the frames what the host wrote, {held['not_read']} were not read: "
                            f"{(held['wrong_first'] + held['not_read_first'])[:LISTED]}")
        syndromes = [known["check"].syndrome(f) for far, f in sorted(frames.get(name, {}).items()) if f"{far:#010x}" in with_cells]
        states[name] = {"words_written": len(puts), "reads": len(shown), "bit_5_shown_after": sum(shown.values()), "the_map_says_it_shows_after": len(after & set(shown)),
                        "reads_the_map_does_not_say_of": len(unsaid & set(shown)), "reads_not_as_the_map_says": len(otherwise),
                        "the_first": [{"read": f"{far:#010x}", "shown": shown[far]} for far in otherwise[:LISTED]], "as_the_map_says": not otherwise,
                        "frames_with_cells_whose_check_is_what_their_content_gives": sum(1 for x in syndromes if x == 0),
                        "frames_with_cells": len(syndromes), "frames_held_to_the_table": held}
    return {"problems": problems, "outcome": "; ".join(f"{name}: bit 5 after {s['bit_5_shown_after']} of {s['reads']} reads, "
                                                       + ("as the map says" if s["as_the_map_says"] else f"{s['reads_not_as_the_map_says']} not as the map says")
                                                       + (f" (of {s['reads_the_map_does_not_say_of']} of them it says nothing)" if s["reads_the_map_does_not_say_of"] else "")
                                                       for name, s in states.items()),
            "states": states, "the_map_holds_on_this_side": all(s["as_the_map_says"] for s in states.values())}


def words_for(known: dict, table, zero: dict, found: dict) -> dict:
    """The words of step 10 and what is said of every read of them, made from what steps 6 and 7 stored (host/bramb_q.py)."""
    made = bq.make(known, table, zero, known["check"], sorted(found))
    return bq.with_reads(known, known["census"], table, zero, known["check"], made)


# ---------------------------------------------------------------------------------------------- where a chain stands
def assess(step: int, root: Path, built: dict[str, dict], known: dict, before: dict[int, dict] | None = None) -> dict:
    """Where the chain of a step stored under `root` stands: every run in order, each with the decision taken after it,
    and then "go on" (with the next run), "complete", "halted" (with the reasons), or "waits": nothing was run and a
    step before is not complete, or the words of step 10 are not written. `known`: what the run script knows of the
    device, without a run, and with it the table of BRAM.2 and the map of S5 (`known_of_the_device`). `before`: the
    complete assessments of the steps before, by step."""
    before = before or {}
    there = sorted(root.iterdir()) if root.is_dir() else []
    names = sorted(p.name for p in there if p.is_dir() and not p.is_symlink() and RUN_DIR.match(p.name))
    out: dict = {"step": f"bram_{st.NAME[step]}", "runs_planned": None, "runs": [],
                 "set_aside": sorted(p.name for p in there if p.is_dir() and not RUN_DIR.match(p.name))}

    def halted(*why: str, waits: bool = False) -> dict:
        out.update(state="waits" if waits and not names else "halted", why=list(why)); return out

    earlier = ORDER[:ORDER.index(step)]
    for s in earlier:
        b = before.get(s)
        if b is None or b["state"] != "complete" or b["step"] != f"bram_{st.NAME[s]}":   # nothing of this step was run: it has not begun, which is no halt
            return halted(f"step {st.NAME[s]} is not complete when its stored runs are taken again" + (f": {b['why'][0]}" if b and b.get("why") else ""), waits=True)
    if step in (7, 9, SWEEP, EDGE):
        known = dict(known, candidates={"frames_with_candidates": before[6]["closing"]["frames_with_candidates"]})
    if step == 10:
        try:
            made = words_for(known, before[7]["closing"]["_table"], before[6]["closing"]["_zero"], before[6]["closing"]["_found"])
        except (ValueError, KeyError) as e:
            return halted(f"the words of the step cannot be made from what steps 6 and 7 stored: {e}")
        try:
            stored = json.loads((root / st.Q.name).read_text())
        except (OSError, ValueError):
            return halted(f"the words of the step are not written ({st.Q.name}: host/bramb_q.py --write)", waits=True)
        if stored != json.loads(json.dumps(made)):
            return halted(f"{st.Q.name} is not what the stored runs of steps 6 and 7 give when its words are made again")
        known = dict(known, candidates=made)
    try:
        planned = runs_of(step, known)
    except ValueError as e:
        return halted(f"the step cannot be planned: {e}")
    out["runs_planned"] = len(planned)
    taken = [p.name for p in there if RUN_DIR.match(p.name) and p.name not in names]
    if taken:
        return halted(f"what has the name of a run and is not a directory: {taken}")
    if names != [f"run{k:02d}" for k in range(len(names))]:
        return halted(f"the run directories are not run00, run01, ... without a gap: {names}")
    if len(names) > len(planned):
        return halted(f"{len(names)} run directories for {len(planned)} runs")
    bases, problems = sets(root, {name: built[name] for name in planned})
    if problems:
        return halted(*problems)
    lists = st.runs(step, known, known["census"], known.get("candidates"))
    held: dict[str, dict] = {}
    for k, name in enumerate(planned):
        held[name] = declared(root, bases[name])            # every run's file is asked for, whether it was run yet or not
        if held[name]["problems"]:
            return halted(*[f"{name}: {p}" for p in held[name]["problems"]])
        if k >= len(names):
            continue
        its = dict(known, bram_run=bramb_judge.SETS[name].KIND)
        try:
            exp = s1a_run.with_plan(name, bases[name], None, its)
        except ValueError as e:
            return halted(f"no plan can be made for {names[k]}: {e}")
        r = read_run(root / names[k], name, exp, its, held[name])
        r["_reads"] = lists[k]["reads"]
        dies = {str(x["die"]) for s in earlier for x in before[s]["runs"]} | {str(x["die"]) for x in out["runs"]}
        if not r["problems"] and dies - {str(r["die"])}:   # of the runs before it, and of the steps this one is made over
            r["problems"].append(f"the runs do not name one die: {sorted(dies | {str(r['die'])})}")
        out["runs"].append(r)
        if r["problems"]:
            r["decision"] = "halt"
            if names[k + 1:]:
                r["problems"].append(f"the run directories after it were not looked at: {names[k + 1:]}")
            return halted(*[f"{names[k]}: {p}" for p in r["problems"]])
        r["decision"] = "go on" if k + 1 < len(planned) else "complete"
    out["made_with"] = {"image_sha256": held[planned[0]]["image_sha256"], "image_from": held[planned[0]]["image_from"], "design_sha256": held[planned[0]]["design_sha256"]}
    if len(names) < len(planned):
        name = planned[len(names)]
        try:                                                # "go on" is said only where the next run can be planned
            s1a_run.with_plan(name, bases[name], None, dict(known, bram_run=bramb_judge.SETS[name].KIND))
        except ValueError as e:
            return halted(f"the next run cannot be planned: {e}")
        out.update(state="go on", next_run=len(names), next_set=name)
        return out
    try:
        if step == 9:
            closing = close_9(out["runs"], before[7]["closing"]["_table"], known)
        elif step == EDGE:
            closing = close_9e(out["runs"], before[7]["closing"]["_table"], known)
        else:
            frames = together(out["runs"])
            closing = (close_6(frames, known) if step == 6 else close_7(frames, before[6]["closing"]["_found"], known) if step == 7
                       else close_8(frames, before[7]["closing"]["_table"], before[6]["closing"]["_as_loaded"], known) if step == 8
                       else close_9s(frames, before[7]["closing"]["_table"], out["runs"], known) if step == SWEEP
                       else close_10(frames, out["runs"], before[7]["closing"]["_table"], known))
    except ValueError as e:
        closing = {"problems": [f"the runs cannot be put together: {e}"]}
    closing["bit_5_shown_after_reads"] = {}
    for r in out["runs"]:
        for state, k in r["bit_5_shown_after_reads"].items():
            closing["bit_5_shown_after_reads"][state] = closing["bit_5_shown_after_reads"].get(state, 0) + k
    closing["the_reads_left_the_memories_alone"] = all((r["memory"] or {}).get("left_alone_by_the_reads") for r in out["runs"]) if step != SWEEP else None
    closing["an_output_moved"] = {}                         # by state, in how many of the runs that had the state the design said so, and in how many runs it was
    for r in out["runs"]:
        moved = (r["memory"] or {}).get("an_output_moved_in") or []
        for state in r["states"]:
            its = closing["an_output_moved"].setdefault(state, {"runs": 0, "of": 0})
            its["of"] += 1
            its["runs"] += state in moved
    closing["halves_whose_output_moved"] = {}               # by state: the halves the design's record names, by port, over all runs that had the state
    for r in out["runs"]:
        for state, by in ((r["memory"] or {}).get("halves_whose_output_moved") or {}).items():
            its = closing["halves_whose_output_moved"].setdefault(state, {"A": [], "B": []})
            for port in "AB":
                its[port] = sorted(set(its[port]) | set(by[port]))
    out["closing"] = closing
    if closing["problems"]:
        return halted(*closing["problems"])
    out["state"] = "complete"
    return out


def product(step: int, a: dict, known: dict) -> tuple[dict, bytes | None]:
    """What a complete chain found, as it is written out, and beside the table its places. Half-open (proposal.md,
    section 3): which half and which address a cell is, and what a content holds, is what our own design put there."""
    c = a["closing"]
    name = PRODUCT[step][:-len(".json")]
    head = {"schema": "bramb_map" if step == 7 else f"bram_{st.NAME[step]}_{name}", "schema_version": 1, "label": "half-open", "design": known.get("name"),
            "runs": [{"dir": r["dir"], "set": r["set"], "states": r["states"], "result_sha256": r["result_sha256"]} for r in a["runs"]], "outcome": c["outcome"],
            "the_reads_left_the_memories_alone": c["the_reads_left_the_memories_alone"], "an_output_moved": c["an_output_moved"],
            "halves_whose_output_moved": c["halves_whose_output_moved"], "bit_5_shown_after_reads": c["bit_5_shown_after_reads"]}
    plain = {k: v for k, v in c.items() if not k.startswith("_") and k not in ("problems", "outcome", "bit_5_shown_after_reads", "the_reads_left_the_memories_alone",
                                                                               "an_output_moved", "halves_whose_output_moved")}
    if step == 6:
        return {**head, "what": "bits of configuration memory of block type 1 that read one way with every cell of the design's block RAMs zero and the other way "
                                "with every cell one, under the design bram_b (docs/bram_plan.md, section 23), and how they lie on the places the table of BRAM.2 "
                                "has for the cells of bram_a (`held_to_the_table_of_bram_a`). `places`: for each frame, which bits follow and which of those "
                                "inverted — each a number in hexadecimal whose bit 32 x word + bit is that bit of the frame, a word of the frame counted from 0 "
                                "as it was read and a bit of it from the least significant.",
                **plain, "places": dec.masks(c["_found"])}, None
    if step == 7:
        frames, raw = dec.table_file(c["_table"])
        ram = known["ram"]
        return {**head, "what": "the place in configuration memory of each content cell of the block RAMs of the design bram_b. The places are in the file named "
                                "here, four bytes a cell, least significant first; cell number (half x words + address) x width + bit, the half counted as `halves` "
                                "lists them, the address and the bit as the design's port A has them (bits 0 to 15 the data, 16 and 17 the parity). In the four "
                                "bytes: bit 0, whether the place reads inverted; bits 1 to 12, the bit of the frame (32 x word + bit, a word of the frame counted "
                                "from 0 as it was read, a bit from the least significant); from bit 13 up, which of `frames`, counted from 0. All ones: no place. "
                                "Each place is the one candidate that spelled the cell's number under d0 to d21. A half's name is the design's own record of what "
                                "was placed where, not something the device showed.",
                **plain, "words": ram["words"], "width": ram["width"], "halves": [h["name"] for h in ram["halves"]], "width_of_port_b": [h["width_b"] for h in ram["halves"]],
                "table": {"file": TABLE_FILE, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}, "frames": [f"{far:#010x}" for far in frames]}, raw
    if step == 8:
        return {**head, "what": "the table of step 7 held to a content it was not made from, all of block type 1 read, and to the frames step 6 stored with the "
                                "memories as the bitstream loaded them; and the two tables put on one another, place by place: which halves of bram_b have their "
                                "cells where the cells of which site of bram_a are, and the rule that says which bit of which half a bit of a site's word is "
                                "(`the_two_designs_on_one_another`; the names of sites and halves are the designs' own records).", **plain}, None
    if step == 9:
        return {**head, "what": "one content with nothing enabled, the reads of a state those of one part alone (docs/bram_plan.md, section 23, \"The outputs\"): "
                                "which halves' outputs moved, by port, and what the design's log holds of each event — the counter, what the outputs then showed, "
                                "and for a word port A showed the addresses of that half that hold it and whether a cell of theirs lies in a frame that was read. "
                                "`said_beforehand_and_whether_it_held`: guesses, none of which halts.", **plain}, None
    if step == SWEEP:
        return {**head, "what": "one content read while the design read its own memories over and over and held every word to the content: what the design "
                                "counted, what its log holds of the first words it found unlike — the half, the address asked, the word got — and the frames of "
                                "that time held to the table (the cells in frames this run did not read are counted as not read).", **plain}, None
    if step == EDGE:
        return {**head, "what": "the content and the states of step 9, the reads of a state those of a part of step 9 without the read that ends with the last "
                                "frame of a column, or that read alone (docs/bram_plan.md, section 30): which halves' outputs moved, by port, beside the halves "
                                "with a cell in a frame that was read and those with a cell in a frame that follows the last frame of a read and was not read "
                                "itself (the frame after is the one the census has next), and what the design's log holds of each event — for a word port A "
                                "showed, the addresses of that half that hold it and whether a cell of theirs lies in a frame read or in such a frame after. "
                                "`said_beforehand_and_whether_it_held`: one guess, said of each part; it halts nothing.", **plain}, None
    return {**head, "what": "words the host wrote over a content of zero so that every frame with cells has the check its content gives by the map of S5 "
                            "(q.json beside this), those words with a cell more in some frames, and zero: after how many reads bit 5 of the status showed, "
                            "state by state, beside what the map said of every read before the runs.", **plain}, None


def stands(step: int, root: Path, a: dict, known: dict, committed=committed) -> str:
    """Why the next step may not be run on what is stored of this one, or "": complete when taken again, its product
    the file its runs give, and the directory in git as it stands."""
    if a["state"] != "complete":
        return f"step {st.NAME[step]} is {a['state']}, not complete, when its stored runs are taken again" + (f": {a['why'][0]}" if a.get("why") else "")
    made, raw = product(step, a, known)
    try:
        stored = json.loads((root / PRODUCT[step]).read_text())
    except (OSError, ValueError):
        return f"{PRODUCT[step]} of step {st.NAME[step]} is not there as a file that can be read"
    if stored != json.loads(json.dumps(made)):
        return f"{PRODUCT[step]} of step {st.NAME[step]} is not what its stored runs give when they are taken again"
    if raw is not None:
        try:
            if (root / TABLE_FILE).read_bytes() != raw:
                return f"{TABLE_FILE} of step {st.NAME[step]} is not what its stored runs give when they are taken again"
        except OSError:
            return f"{TABLE_FILE} of step {st.NAME[step]} is not there as a file that can be read"
    return committed(root)


def write_out(step: int, root: Path, a: dict, known: dict, say=lambda *_: None) -> None:
    """The product of a complete chain beside its runs; of one that is not complete, none — what an earlier look at
    these runs left is taken away."""
    files = [root / PRODUCT[step]] + ([root / TABLE_FILE] if step == 7 else [])
    if a["state"] == "complete":
        made, raw = product(step, a, known)
        files[0].write_text(json.dumps(made, indent=1) + "\n")
        if raw is not None:
            files[1].write_bytes(raw)
        return
    for path in files:
        if path.exists():
            path.unlink()
            say(f"{path.name} taken away: the chain is not complete as it is stored now")


def drive(step: int, root: Path, built: dict[str, dict], known: dict, runner, before: dict[int, dict] | None = None, before_stands: str = "", max_new: int | None = None,
          say=lambda *_: None, committed=committed, refuses=lambda name, out: "") -> dict:
    """Go on with the chain until it is complete or halts (or `max_new` runs have been added). `runner(name, out)`
    makes the run of a set and leaves its files in `out`. After every run the whole chain is assessed again from what
    is stored. Until a run may be made the chain is "held", which is not a halt; "blocked" beside it says that a run
    could not be started."""
    root.mkdir(parents=True, exist_ok=True)
    added = 0
    while True:
        a = assess(step, root, built, known, before)
        write_out(step, root, a, known, say)
        (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
        if a["runs"]:
            last = a["runs"][-1]
            say(f"{last['dir']}: {last['kind']}, {last.get('frames', '?')} frames — {last['decision']}")
        if a["state"] != "go on" or (max_new is not None and added >= max_new):
            return a
        name, out = a["next_set"], root / f"run{a['next_run']:02d}"
        planned = [st.set_of(step, k) for k in range(a["runs_planned"])]
        bases, _ = sets(root, {n: built[n] for n in planned})
        blocked = False
        why = f"no run of step {st.NAME[step]}: {before_stands}" if before_stands else ""
        if not why and step == 6 and a["runs"]:
            why = committed(root / "run00")
            why = why and f"no second run before the first is committed: {why}"
        if not why and step == 10 and not a["runs"]:       # the one file: this directory holds chain.json too, written just above, and
            why = committed(root / st.Q.name)               # a chain that asked of its own state could never be let go on
            why = why and f"no run before the words and what is said of them are committed: {why}"
        if not why:
            why = ready(root, bases[name]) or refuses(name, out)
            why, blocked = why and f"nothing was sent: {why}", bool(why)
        if not why:
            if not a["runs"]:                               # what every run of this chain is made with, kept with them before the first
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
                for n in planned:
                    (root / kept_name(n)).write_text(json.dumps(built[n], indent=1) + "\n")
            try:
                runner(name, out)
            except RuntimeError as e:                       # the runner could not begin (the board did not come up fresh): nothing was run
                why, blocked = str(e), True
        if why:
            a["held"] = why
            if blocked:
                a["blocked"] = True
            (root / "chain.json").write_text(json.dumps(brief(a), indent=1) + "\n")
            return a
        out.mkdir(exist_ok=True)                            # a run that left nothing behind is a run directory without a record: a halt
        added += 1


def table_of_bram_a(root: Path = TABLE_OF_BRAM_A, design: Path = sta.DESIGN, committed=None) -> dict:
    """The table of BRAM.2 as it is stored — the file its description names, by its sha256 — and the description of
    the design it is of. With `committed`, only as it is in git: so it is asked before a run is sent and before the
    words of step 10 are made; looking at what is stored asks git nothing of it, as it asks nothing of the map of S5
    (a copy of the tree without its repository can be looked at)."""
    why = committed(root) if committed else ""
    if why:
        raise ValueError(f"the table of BRAM.2 is not in git as it stands: {why}")
    said = json.loads((root / "table.json").read_text())
    raw = (root / said["table"]["file"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != said["table"]["sha256"]:
        raise ValueError("the table of BRAM.2 is not the file its description names")
    its = json.loads(design.read_text())
    return {"design": its, "table": dea.table_from([int(f, 16) for f in said["frames"]], raw, its), "sha256": said["table"]["sha256"]}


def known_of_the_device(committed=None) -> dict:
    """What the chains are held to on the device: what the run script gives the judge of a run of step 6, without the
    run; the table of BRAM.2 ("bram_a"), with `committed` only as it is in git; and the map of S5 ("check")."""
    import check_word
    known = {k: v for k, v in s1a_run.known_for(st.set_of(6, 0)).items() if k != "bram_run"}
    return dict(known, bram_a=table_of_bram_a(committed=committed), check=check_word.stored_map())


def up_to(step: int, dirs: dict[int, Path], known: dict, committed=committed) -> tuple[dict[int, dict], str]:
    """The assessments of the steps before this one, each taken again, and why the first of them that does not stand
    does not."""
    before: dict[int, dict] = {}
    for s in ORDER[:ORDER.index(step)]:
        before[s] = assess(s, dirs[s], built_sets(s), known, before)
        why = stands(s, dirs[s], before[s], known, committed)
        if why:
            return before, why
    return before, ""


def words_of_step_10(committed=committed) -> dict:
    """The words of step 10 from what is stored of the steps before it, each taken again: what host/bramb_q.py writes."""
    known = known_of_the_device(committed)
    before, why = up_to(10, DIRS, known, committed)
    if why:
        raise ValueError(f"no words of step 10: {why}")
    return words_for(known, before[7]["closing"]["_table"], before[6]["closing"]["_zero"], before[6]["closing"]["_found"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=sorted(STEP_ARG, key=lambda n: ORDER.index(STEP_ARG[n])))
    ap.add_argument("--dir", type=Path)
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--max-new", type=int, help="add at most this many runs, then stop where the chain stands")
    a = ap.parse_args()
    step = STEP_ARG[a.step]
    root = a.dir or DIRS[step]
    if a.go and step == 10 and root.resolve() != DIRS[step].resolve():
        print(f"REFUSED: the run script reads the words of step 10 where the step's own directory has them ({st.Q.relative_to(ROOT)}): no run into another"); return 2
    try:
        known = known_of_the_device(committed if a.go else None)     # no run over a table of BRAM.2 that is not in git as it stands
        built = built_sets(step)
        before, why = up_to(step, DIRS, known, committed if a.go else (lambda _: ""))   # looking asks git nothing
    except (OSError, ValueError) as e:
        print(f"REFUSED: the sets of the steps cannot be had: {e}"); return 2
    if not a.go:
        state = assess(step, root, built, known, before)
    elif why:
        print(f"HELD: no run of step {a.step}: {why}")
        return 1
    else:
        state = drive(step, root, built, known, board_runner(root), before, max_new=a.max_new, say=lambda line: print(line, flush=True), refuses=refusal)
    print(json.dumps({k: v for k, v in brief(state).items() if k not in ("runs", "made_with")}, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    print(f"{len(state['runs'])} run(s) stored of {state['runs_planned']}; the chain: {state['state']}")
    return 0 if state["state"] in ("complete", "go on") and not state.get("blocked") else 1


if __name__ == "__main__":
    sys.exit(main())
