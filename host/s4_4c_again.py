#!/usr/bin/env python3
"""S4.4e, round 2: the new image shown to be the old where nothing new is asked — docs/s4_plan.md, sections 63 and 69.

    s4_4c_again.py --dir DIR          say what the run stored in DIR shows against the stored run; touches no serial port, writes nothing
    s4_4c_again.py --dir DIR --go     make the run on the board first — once: a run that is stored is not made again

Round 2 of S4.4e changes the prober image: a write block may be of a second form. Every set made before is of the
first form and stays word for word what it was. So one of them is made again with the new image, as S3.0 and S4.0
did for theirs: **run 1 of S4.4c** (the set `s4_4c1`, one place of the shift registers turned over by a write and
turned back), whose stored run is that of 2026-12-11 (evidence/s4_4c_17A6/run00).

DIR is a chain of one run: DIR/run00, the image kept beside it. Both runs — the stored one and the one made again —
are taken from their files and judged again from their raw words, each against the set it was made with, and held
as the chain of S4.4c holds a run (host/s4_4c_chain.py, `read_run`, used here and not changed): the image, the
design, the lists and the write block in the record, the card copy, the verdict stored beside the result.

**Then the two are compared.** The run made again is to have passed, with nothing left to the owner, and to have
been made with **the set of the stored run but for the image** — and with another image. And it is to have **set
down what the stored run set down**:

  * what the design read at its 32 outputs, at every set of readings;
  * the bits of the frames that are other than the base, in every state;
  * bit 5 of the status, after the same records;
  * and with them the table of the place, every write as the judge has it, the five registers, the write block,
    the lists, and of every record what was read where — the hash of every frame — and of the record of a write
    which entry of the list it was, the guard's word, that the stream was sent, and the hash of that stream.

**Set down and not held**, being of the moment: the design's counter, how many polls a transfer took, the status
words between the parts of a record, the words of the header U-Boot leaves.

Anything else is a halt, and nothing is run again. After a halt in a run that wrote, the board is switched off and
on by hand before anything else is done with it.

That a block of the first form still stops at a bit that is not what was sent is held on the twin
(tests/test_prober_s4.py), not on the board.

Nothing here knows where a place lies, or what an address word means."""
from __future__ import annotations

import argparse
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s1a_run  # noqa: E402
import s4_4c_chain  # noqa: E402
import s4_4c_judge  # noqa: E402
import s4_4c_states as stc  # noqa: E402
from s2_2_chain import KEPT_IMAGE, came_up_fresh, declared, ready  # noqa: E402
from s4_3_chain import AFTER_A_HALT  # noqa: E402

KIND, RUN = stc.PLACE, 1
SET = stc.set_name(KIND, RUN)
STORED = ROOT / "evidence" / "s4_4c_17A6"                  # the chain of S4.4c as it was made, 2026-12-11
RUN_DIR = "run00"                                          # the stored run of the set, and the one made again
OF_THE_IMAGE = ("image_sha256", "image_bytes", "image_crc32")
# What of a verdict is to be the same in the two runs; and of each record.
SAME = ("the_design_read", "frames", "bit_5", "table", "writes", "registers", "registers_held_to", "run", "write_block", "list", "params",
        "init_edges", "init_edges_before_the_run", "expected_console", "problems", "verdict")
OF_A_RECORD = ("index", "far", "frames", "words", "kind", "op", "register", "code", "state", "value_read", "frame_sha256", "pad_all_zero", "survivors",
               "entry_of_the_write_list", "guard_word", "sent", "stream_sha256")
# And what is of the moment, set down: of the header, of the design's side, of a record.
OF_THE_MOMENT = {"header": ("sp", "r9", "sctlr", "cpsr"), "pl": ("counter_first", "counter_last", "counter_largest_step"), "records": ("polls", "int_sts", "int_sts_after")}


def stored_set(root: Path, known: dict) -> dict:
    """The set kept with a chain, as a run is given it."""
    return s1a_run.with_cor1(SET, json.loads((root / f"expected_{SET}.json").read_text()), known)


def taken(root: Path, exp: dict, known: dict) -> tuple[dict, dict | None]:
    """The run stored under `root`, as the chain of S4.4c reads a run, and its verdict judged again from the raw words
    (None if the chain's reading found something wanting)."""
    held = declared(root, exp)
    if held["problems"]:
        return {"dir": RUN_DIR, "problems": list(held["problems"]), "owners": []}, None
    r = s4_4c_chain.read_run(root / RUN_DIR, KIND, {RUN: exp}, {RUN: known}, held)
    r["made_with"] = {k: v for k, v in held.items() if k != "problems"}
    if r["problems"]:
        return r, None
    raw = (root / RUN_DIR / "result.bin").read_bytes()
    v = json.loads(json.dumps(s4_4c_judge.judge_run(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp), KIND, RUN)))
    return r, v


def compare(stored: dict, again: dict) -> dict:
    """The two verdicts: what is the same, what is not, and what is of the moment."""
    same = {key: stored.get(key) == again.get(key) for key in SAME}
    of = [[{f: r.get(f) for f in OF_A_RECORD} for r in v.get("records") or []] for v in (stored, again)]
    same["records"] = bool(of[0]) and of[0] == of[1]
    rest = {key: sorted(k for k in set(stored.get(key) or {}) | set(again.get(key) or {})
                        if k not in OF_THE_MOMENT[key] and (stored.get(key) or {}).get(k) != (again.get(key) or {}).get(k)) for key in ("header", "pl")}
    same["header"], same["pl"] = not rest["header"], not rest["pl"]
    moment = {key: {k: [(v.get(key) or {}).get(k) for v in (stored, again)] for k in OF_THE_MOMENT[key]} for key in ("header", "pl")}
    moment["records"] = {f: sum(1 for a, b in zip(stored.get("records") or [], again.get("records") or []) if a.get(f) != b.get(f)) for f in OF_THE_MOMENT["records"]}
    return {"same": same, "not_the_same": sorted(k for k, v in same.items() if not v), "other_words_of_the_header_and_the_design_s_side": rest,
            "of_the_moment": moment}


def assess(root: Path, exp: dict, known: dict, stored_root: Path = STORED) -> dict:
    """Where DIR stands: "not made", "the same", or "halted" with the reasons. `exp`: the set the run made again is
    held to; `known`: what the judge is given."""
    out: dict = {"step": "s4_4e", "round": 2, "what": f"{SET} made again with the image of round 2", "set": SET,
                 "stored": {"dir": s4_4c_judge.named(stored_root / RUN_DIR)}, "again": None}

    def halted(*why: str) -> dict:
        out.update(state="halted", why=list(why), after_a_halt=AFTER_A_HALT); return out

    try:
        old_exp = stored_set(stored_root, known)
    except (OSError, ValueError) as e:
        return halted(f"the set of the stored run cannot be had: {type(e).__name__}: {e}")
    old, old_v = taken(stored_root, old_exp, known)
    out["stored"].update({k: old.get(k) for k in ("set", "outcome", "judge", "result_sha256", "made_with")})
    if old["problems"] or old["owners"] or old_v is None or old_v["verdict"] != "PASS":
        return halted(*[f"the stored run: {p}" for p in old["problems"] + old["owners"]] or ["the stored run is not one that passed"])
    there = (root / RUN_DIR).exists()
    if not there:
        out["state"] = "not made"
        return out
    new, new_v = taken(root, exp, known)
    out["again"] = {k: new.get(k) for k in ("dir", "set", "outcome", "judge", "result_sha256", "made_with", "place", "rule", "cell", "writes", "registers",
                                            "bit_5", "status_bits_other_than_bit_5")}
    if new["problems"]:
        return halted(*[f"{RUN_DIR}: {p}" for p in new["problems"]])
    if new["owners"] or new_v is None or new_v["verdict"] != "PASS":
        return halted(*[f"{RUN_DIR}: {p}" for p in new["owners"]] or [f"{RUN_DIR}: the run is not one that passed"])
    but_for_the_image = {k: v for k, v in exp.items() if k not in OF_THE_IMAGE} == {k: v for k, v in old_exp.items() if k not in OF_THE_IMAGE}
    another = exp.get("image_sha256") != old_exp.get("image_sha256")
    out.update(the_set_is_the_stored_run_s_but_for_the_image=but_for_the_image, the_image_is_another=another, **compare(old_v, new_v))
    why = []
    if not but_for_the_image:
        why.append("the run was not made with the set of the stored run: more than the image is other")
    if not another:
        why.append("the run was made with the image of the stored run: nothing is shown of another")
    if out["not_the_same"]:
        why.append(f"the run made again did not set down what the stored run set down: {out['not_the_same']}")
    if why:
        return halted(*why)
    out["state"] = "the same"
    out["what_it_shows"] = ("the image of round 2, given a set of the first form, did on the board what the image before it did: the same reads, the same two "
                            "writes, every frame read the same, the design reading the same, bit 5 after the same records")
    out["what_it_cannot_show"] = "anything of a block of the second form; anything of a set other than this one; that a stop of the old image is still a stop (held on the twin)"
    return out


def drive(root: Path, exp: dict, known: dict, runner, refuses=lambda out: "", stored_root: Path = STORED) -> dict:
    """Make the run if it is not stored, then say where DIR stands and write that beside the run (again.json). No run
    is made if the stored run is not to be relied on, if the image the run script would load is not the one the set
    declares, or if the run script's own dry run has something to say against it: then DIR is "held"."""
    root.mkdir(parents=True, exist_ok=True)
    a = assess(root, exp, known, stored_root)
    if a["state"] == "not made":
        why = ready(root, exp) or refuses(root / RUN_DIR)
        if not why:
            if not (root / KEPT_IMAGE).exists():
                (root / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
            try:
                runner(root / RUN_DIR)
            except RuntimeError as e:                    # the runner could not begin (the board did not come up fresh): nothing was run
                why = str(e)
        if why:
            a["held"] = f"nothing was sent: {why}"
        else:
            (root / RUN_DIR).mkdir(exist_ok=True)        # a run that left nothing behind is a run directory without a record: a halt
            a = assess(root, exp, known, stored_root)
    (root / "again.json").write_text(json.dumps(a, indent=1) + "\n")
    return a


def refusal(out: Path) -> str:
    """What the run script says if it would refuse the run into this directory, from its own dry run."""
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", SET, "--out", str(out), "--dry-run"], capture_output=True, text=True)
    return "" if r.returncode == 0 else ((r.stdout + r.stderr).strip().splitlines() or ["it ended with a code and said nothing"])[-1]


def board_runner(root: Path):
    """The run on the board: a U-Boot `reset` (as before every run so far), then the run script."""
    import os
    os.environ["SELFMAP_CONSOLE_LOG"] = str(root / "resets_console.log")
    from uboot_console import UB

    def run(out: Path) -> None:
        came_up_fresh(UB, out.name)
        r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), "--stage", SET, "--go", "--out", str(out)], capture_output=True, text=True)
        (root / f"{out.name}.out").write_text(r.stdout + r.stderr)
    return run


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args(argv)
    try:
        exp, known = s1a_run.set_of(SET), s1a_run.known_for(SET)
    except (OSError, ValueError) as e:
        print(f"REFUSED: the set cannot be had: {e}"); return 2
    if a.go:
        state = drive(a.dir, exp, known, board_runner(a.dir), refuses=lambda out: (lambda why: f"the run script refuses the run ({why})" if why else "")(refusal(out)))
    else:
        state = assess(a.dir, exp, known)
    print(json.dumps(state, indent=1))
    if state.get("held"):
        print(f"HELD: {state['held']}")
    if state["state"] == "halted":
        print(f"HALTED — {AFTER_A_HALT}")
    print(f"{SET} made again: {state['state']}")
    return 0 if state["state"] in ("the same", "not made") and not state.get("held") else 1


if __name__ == "__main__":
    sys.exit(main())
