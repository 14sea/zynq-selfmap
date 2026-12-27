#!/usr/bin/env python3
"""BRAM.16, BRAM.17 and BRAM.14, the write side of block RAM made again, as chains of their runs — docs/bram_plan.md,
sections 48 and 53.

    bramp_chain.py 16|17|14                    say where the step's chain stands; touches no serial port, writes nothing
    bramp_chain.py 16|17|14 --go [--max-new N] go on with it on the board, run after run, until it is complete, held or halted
    --dir DIR                                  another directory than the step's own

    step  directory                what it leaves when it is complete
    16    evidence/bram_16_17A6    places.json: for each side of a stretch, which bits of the gap let a cell keep its write
    17    evidence/bram_17_17A6    cells.json: the cells turned over and back, each write with the place of its memory
    14    evidence/bram_14_17A6    write_table.json: the sample — cells of every memory, each turned over and back

What a chain is, and what halts it, is what host/bramw_chain.py says of the chains of BRAM.12 to BRAM.14: the state is
the stored runs and nothing else; each is judged again from its raw words (host/bramp_judge.py) before it is relied
on; run 0 of a step is made alone, and no further run before its run00 is in git as it stands; anything that is not a
passing run with every line holding halts it, and nothing is run again. Beyond that:

**A run's record must show the L2 cache's control word read at the prompt with bit 0 clear** — the image refuses a
run otherwise, and the record is held to having asked.

**The search (16).** A passing run halts the chain where a bit of the gap read other after a write than before it:
the writes after it then went out with more than one bit other than the read side stored, and what they show is not
of one bit alone. The run of the low side halts it where the search did not find what was said beforehand — one bit
and no other, the one that reads one, and the last write turning the cell back. Of the high side nothing was said
beforehand, and whatever a passing run of it found is written down: a side for which no bit alone lets a cell keep
its write has no place, the step is complete, and no list of the steps after it can be made (host/bramp_states.py).

**The search of BRAM.16 halted at its first write** (docs/bram_plan.md, section 56): a bit of the gap that keeps
what it is sent reads in the frame after as well, and its lists name no place there. It stays here as it was built and
as it halted. The search was made again, BRAM.18 (host/bramr_states.py, host/bramr_chain.py; sections 57 to 62), and
it is that step's product the two steps after the search go by.

**The two steps after it (17, 14)** are run only where BRAM.18 stands when its stored runs are taken again, only over
sets that are the lists made now from what its product says — asked before anything is sent — and only while what is
said beforehand of them, made again for the lists with the places (host/bramp_predict.py; docs/bram_plan.md, section
49, point 6), is stored, in git, and what that program gives now."""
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
import bramp_judge  # noqa: E402
import bramp_predict  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_chain  # noqa: E402
import bramw_judge  # noqa: E402
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import status_seen  # noqa: E402
from bramb_chain import committed  # noqa: E402
from bramw_chain import AFTER_A_HALT, IMAGE_WORDS, brief  # noqa: E402
from s2_2_chain import KEPT_IMAGE, RUN_DIR, came_up_fresh, crc, declared, ready  # noqa: E402
from s4_3_chain import bound  # noqa: E402

ORDER = st.STEPS
DIRS = {step: ROOT / "evidence" / f"bram_{step}_17A6" for step in ORDER}
DIRS[st.SEARCH_AGAIN] = st.PLACES.parent                 # the search made again, BRAM.18 (host/bramr_chain.py): no step of this program, and the one the two after the search go by
PRODUCT = {st.SEARCH: st.PLACES.name, st.THERE_AND_BACK: "cells.json", st.SAMPLE: "write_table.json"}
READ_SIDE = {step: (st.TABLE, st.TABLE.parent / "table.bin", bramw_judge.BASES[st.CONTENT[step]][0]) for step in ORDER}
L2_CMD = f"md.l {s1a_run.L2C_CTRL:08x} 1"


def built_sets(step: int) -> list[dict]:
    missing = [st.set_name(step, k) for k in range(st.RUNS[step]) if st.set_name(step, k) not in s1a_run.STAGES]
    if missing:
        raise ValueError(f"there is no set {missing[0]}: the sets of BRAM.{step} are made from what the search made again (BRAM.18) found, and that is not stored")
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


def l2_shown(rec: dict) -> str:
    """Why a run's record does not show the L2 cache's control word read with bit 0 clear before the start, or ""."""
    steps = rec.get("steps") if isinstance(rec.get("steps"), list) else []
    cmds = [s.get("cmd") if isinstance(s, dict) and isinstance(s.get("cmd"), str) else "" for s in steps]
    go = f"go {s1a_run.IMG_ADDR:08x}"
    before = steps[:cmds.index(go)] if go in cmds else []
    read = [s1a_run.whole(L2_CMD, s.get("reply") if isinstance(s.get("reply"), str) else "") for s in before if isinstance(s, dict) and s.get("cmd") == L2_CMD]
    if not read or any(x is None for x in read):
        return "the run record does not show the L2 cache's control word read whole before the start"
    if any(x[0] & 1 for x in read):
        return f"the run record shows the L2 cache on before the start (its control word read {read[0][0]:#010x})"
    return ""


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
    out["result_sha256"] = hashlib.sha256(raw).hexdigest()
    try:
        v = json.loads(json.dumps(bramp_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), step, k)))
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
    searching = step == st.SEARCH
    out.update(written=run.get("written"), lines=len(table), lines_that_hold=sum(1 for row in table if row.get("the_design_agrees" if searching else "follows")),
               writes=len(v.get("writes") or []), registers={name: (entry or {}).get("value") for name, entry in (v.get("registers") or {}).items()},
               die=pl.get("die"), an_output_moved_in=pl.get("an_output_moved_in"),
               status_bits_other_than_bit_5=sorted({b["bit"] for s in (status_seen.seen(v), status_seen.seen_after(v)) for b in s["bits"]} - {5}))
    if searching:
        by_read = bit5.get("by_the_frames_read") or {}
        out.update(search=v.get("search"), bit_5={"as_said": bit5.get("as_the_frames_read_say"), "shown_after": len(bit5.get("shown_after_records") or []),
                                                  "not_as_the_frames_read_say": by_read.get("not_as_they_say"), "nothing_said_of": len(by_read.get("nothing_said_of") or []),
                                                  "still_set_after_clearing": bit5.get("still_set_after_clearing")})
    else:
        out.update(the_second_frame_of_a_stream=run.get("the_second_frame_of_a_stream"),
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
        if not out["bit_5"]["as_said"]:
            bad("A PASSING RUN, and bit 5 of the status is not as " + ("the map of the check bits says of the frames each record read" if searching else "it was said beforehand")
                + " — going on is the owner's to say")
        if out["bit_5"]["nothing_said_of"]:
            bad(f"A PASSING RUN, and nothing could be said of bit 5 after {out['bit_5']['nothing_said_of']} of its records: the map of the check bits has no word for a "
                "place of a frame read — going on is the owner's to say")
        if searching:
            found = out["search"] or {}
            if found.get("bits_of_the_gap_that_read_other_after_a_write"):
                bad(f"A PASSING RUN, and bit(s) {found['bits_of_the_gap_that_read_other_after_a_write']} of the gap read other after a write than before it: the writes "
                    "after it went out with more than one bit other than the read side stored, and what they show is not of one bit alone — going on is the owner's to say")
            if found.get("said_beforehand") is not None and not found.get("as_said"):
                bad(f"A PASSING RUN, and the search did not find what was said beforehand: a cell kept its write with bit(s) {found.get('kept_with')} of the gap; said was "
                    f"{found['said_beforehand'].get('kept_with')}, and that the last write turns the cell back — going on is the owner's to say")
    out["_table"] = table
    return out


def close(step: int, runs: list[dict], known: dict) -> dict:
    """The runs together. The search: what each side found. The steps after it: the tables as BRAM.11 closes them —
    the lines of the rule, each once, at its place, holding."""
    if step != st.SEARCH:
        return bramw_chain.close(st.OF_BRAM_11[step], runs, known)
    out: dict = {"problems": [], "sides": {}}
    for r in runs:
        found = r.get("search") or {}
        if found.get("side") != st.SIDES[r["run"]] or found.get("writes_that_asked_a_bit") != found.get("bits_of_the_gap") or not found.get("bits_of_the_gap"):
            out["problems"].append(f"{r['dir']}: the run did not ask every bit of the gap of the {st.SIDES[r['run']]} side")
            continue
        out["sides"][found["side"]] = {"place": found["place"], "kept_with": found["kept_with"], "bits_of_the_gap": found["bits_of_the_gap"],
                                      "bits_of_the_gap_that_read_one": found["bits_of_the_gap_that_read_one"], "said_beforehand": found["said_beforehand"],
                                      "as_said": found["as_said"], "the_cell_stands_turned_over_at_the_end": found["the_cell_stands_turned_over_at_the_end"]}
    if not out["problems"] and sorted(out["sides"]) != sorted(st.SIDES):
        out["problems"].append(f"the runs gave an answer for {sorted(out['sides'])}, not for each side once")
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


WHAT = {st.SEARCH: "for a cell of a block RAM on each side of a stretch — two memories whose cells lie one below the other in the same frames, with bits that are no cell "
                   "between them (the gap) — which of those bits, sent other than it reads while the cell was turned over by a write through the configuration port and "
                   "every other bit was sent as read, let the cell keep the write: by the cell's bit as the frame read afterwards, and by the design, which then read that "
                   "bit of that word through port A and port B, and whose check of every word of every memory counted the words unlike the content. `place` is the lowest "
                   "such bit, null where there is none",
        st.THERE_AND_BACK: bramw_chain.WHAT[13] + ". Each write was sent with the place of the cell's memory — the bit of the gap the search made again (BRAM.18) found for its side — "
                                                  "other than it reads",
        st.SAMPLE: bramw_chain.WHAT[14] + ". Each write was sent with the place of the cell's memory — the bit of the gap the search made again (BRAM.18) found for its side — other "
                                          "than it reads"}
NOT_SAID_OF_THE_SEARCH = ("what any bit of the gap is; anything of two of them sent other than they read together; anything of a stretch, a frame or a cell the search did "
                          "not write — that the same bit serves every memory on that side is what BRAM.17 and BRAM.14 then ask of 120 memories")


def product(step: int, a: dict, known: dict) -> dict:
    """What a complete chain found, as it is written out. Half-open (proposal.md, section 3): which memory a cell is of
    is what our own design put there."""
    if step != st.SEARCH:
        was = bramw_chain.product(st.OF_BRAM_11[step], a, known)
        return dict(was, schema={st.THERE_AND_BACK: "bram_17_cells", st.SAMPLE: "bram_14_write_table_with_places"}[step], what=WHAT[step],
                    not_said=was["not_said"].replace("anything of the ten places of a frame that read one, of", "anything of the bits between the cells of two memories but that "
                                                     "the place was sent other than it reads; anything of"), each_write_with_the_place_of_its_memory=known.get("places"))
    return {"schema": "bram_16_places", "schema_version": 1, "label": "half-open", "design": known.get("name"), "content": st.CONTENT[step], "what": WHAT[step],
            "not_said": NOT_SAID_OF_THE_SEARCH, "sides": a["closing"]["sides"],
            "runs": [{"dir": r["dir"], "set": r["set"], "written": r["written"], "result_sha256": r["result_sha256"]} for r in a["runs"]],
            "entries": [dict(row, run=r["dir"], side=st.SIDES[r["run"]]) for r in a["runs"] for row in r["_table"]]}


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
    for path in READ_SIDE[step]:
        why = committed(path)
        if why:
            return f"the read side is not in git as it stands ({s1a_run.named(path)}): {why}"
    return ""


def sets_stand(step: int, built: list[dict], known: dict) -> str:
    """Why the sets of the step are not the lists made now from what was given, or "": every set's lists — the reads,
    the accesses, the write block — and what the run may write are the plan's of its run."""
    for k, exp in enumerate(built):
        p = st.plan_of(step, k, known, known["census"], known["table"], frames=(known.get("as_stored") or {}).get("frames"), places=known.get("places"))
        mine = s1a_run.planned_words(exp)
        if mine[32:] != s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"] or mine[19] != p["may_write"] or mine[20] != p["writes"]:
            return f"the set {st.set_name(step, k)} is not the lists the step has for that run now: the sets are to be built again"
    return ""


def up_to(step: int, dirs: dict[int, Path], committed=committed) -> str:
    """Why the steps before this one do not stand, each taken again from what is stored; "" if they do. The search the
    two steps after it go by is the one made again, BRAM.18 (host/bramr_chain.py; docs/bram_plan.md, sections 60 to
    62): the search of BRAM.16 halted at its first write, found no place, and is asked nothing here."""
    for s in ORDER[:ORDER.index(step)]:
        if s == st.SEARCH:
            import bramr_chain                               # here and not above: that program reads this one
            why = bramr_chain.stands_now(dirs[st.SEARCH_AGAIN], committed)
        else:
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
            found = last.get("search") or {}
            say(f"{last['dir']}: {last.get('writes', '?')} write(s), {last.get('lines_that_hold', '?')} of {last.get('lines', '?')} lines hold, bit 5 "
                + ("as said" if (last.get("bit_5") or {}).get("as_said") else "NOT as said" if "bit_5" in last else "?")
                + (f", the {found.get('side')} side: a cell kept its write with bit(s) {found.get('kept_with')} of the gap" if found else "")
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


def prediction_stands(committed=committed, path: Path = bramp_predict.STORED, now=bramp_predict.now) -> str:
    """Why no run of BRAM.17 or BRAM.14 may be sent with what is said beforehand as it lies there, or "": stored, what
    the program gives now from the lists with the places, and in git as it stands (section 49, point 6)."""
    try:
        stored = json.loads(path.read_text())
    except (OSError, ValueError):
        return f"what is said beforehand of the lists with the places is not stored as a file that can be read ({s1a_run.named(path)})"
    try:
        given = json.loads(json.dumps(now()))
    except (OSError, ValueError) as e:
        return f"what is said beforehand cannot be made again from what is stored: {e}"
    if stored != given:
        return f"what is said beforehand ({s1a_run.named(path)}) is not what host/bramp_predict.py gives now"
    why = committed(path)
    return why and f"what is said beforehand is not in git as it stands ({s1a_run.named(path)}): {why}"


def before(step: int, built: list[dict], known: dict, dirs: dict[int, Path] = DIRS, committed=committed, prediction_stands=prediction_stands) -> str:
    """Why no run of the step may be sent, or "": the read side in git as it stands; the steps before it standing; and
    for the two steps after the search, what was said beforehand standing and the sets being the lists made now."""
    why = read_side_stands(step, committed) or up_to(step, dirs, committed)
    if not why and step != st.SEARCH:
        why = prediction_stands(committed) or sets_stand(step, built, known)
    return why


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
        why = before(step, built, known) if a.go else ""                # looking asks git nothing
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
