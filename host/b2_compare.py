#!/usr/bin/env python3
"""B2: a run of the second die held to the stored run of `17A6` of the same set — docs/second_board_plan.md, section 3.

    b2_compare.py run --stored <the run of 17A6> --second <the run of the second die> [--die 0x...]
    b2_compare.py made --stored <a file the chain of 17A6 wrote> --second <the file the other chain wrote>
    b2_compare.py all --board <the name of the second board in its directories>

It prints what it found as JSON. It ends in 0 where all that is held is the same, in 1 where something that is held
is not, and in 2 where the two cannot be held together at all, with the reason.

**A run.** Both results are judged again from their raw words, each by the judge of its set as that judge is now,
given what the run script gives it. The comparison reads what the judge then sets down of each, and the record the
run script kept of each. It changes no judge and no table, and it judges nothing itself: where the two verdicts are
the same word for word in all that is held, the second die's run is as the run of `17A6`.

**Everything the judge sets down of a run is held, but what is named below as not held.** A place of a verdict is
counted under the point of the plan it belongs to (UNDER); what belongs to none by name is counted under point 2, as
what the judge says of the run.

  1  the same question       the set and its share; the parameter block, the design and each list, by the checksum
                             the board gave of it or byte for byte; the second die's run had the image the plan names
  2  the same verdict        PASS — of the one control, FAIL — with the same problems and the same end
  3  the same records        as many, and record for record the same kind, address, number of frames and register
  4  the same frames         every frame that was read, by the digest the judge takes of it, and what it made of them
  5  the same status         every status word; bit 5 after the same records; and no bit beside the usual ones that no
                             stored run of 17A6 that passed has shown
  6  the same registers      every value a register read, and what the judge says of the registers
  7  the same design words   what the design gave, but for the kinds below

**Not held** (NOT_HELD), counted where they differ and set down: the polls of a transfer; the two words of U-Boot's
own context in the header; the number of the die, which has its own rule; the design's free-running counter; and, in
the designs of block RAM, whether, how often and where an output moved while frames were read.

**The runs of S3.4** (CAPTURES) read their frames after a capture, which takes every flip-flop of the design. Their
frames are not held by the digests. Each place of the table is held instead, bit for bit in every record — the places
are those the run of 17A6 found to follow a probe, which its judge held to part 1 — and every other bit that differs
is counted and set down. What the judge counts of those other bits is not held either.

**The number of the die** (section 7). Where the design gives it, the second die's must be another than 17A6's; and,
where --die names the number the series read before, it must be that one.

**What a chain wrote** (`made`): entry for entry the same, but the digest of a run's result wherever a file names its
runs (`result_sha256`).

**The plan as a whole** (`all`): the fifty runs of section 4 (PLAN) in the order of the board, each run of the second
die in `evidence/<step>_<board>` held to the run of 17A6 of the same name, and each file a chain wrote there to the
file of 17A6. A run or a file that is not there does not hold.

It reads no database, grades nothing and makes no run."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s1a_run  # noqa: E402
import status_seen  # noqa: E402
from s1b0_judge import DATA, FRAME, REC  # noqa: E402

SCHEMA, SCHEMA_VERSION = "b2_comparison", 1
IMAGE = "a895b78a39b2e123e30bfdcc93d274bf8083f897f30f7eccacd4eb7fe6550fd1"   # the image of every run of the second die (section 3, point 1)
CONTROLS = ("bram_13_0",)                            # the one set whose run of 17A6 did not pass, and is held to as it is (section 6)
CAPTURES = ("s3_4w",)                                # the sets whose frames are read after a capture (section 3, point 4)
SHOWN_BY_RUNS_THAT_PASSED = (5,)                     # the bits of the status, beside the usual ones and the errors, that a stored run of 17A6 that passed has shown; tests/test_board_evidence.py counts them again
LISTS = ("list.bin", "acc.bin", "wblk.bin")          # what a run is sent beside its parameters, as the run script leaves it beside the run
RUN_NAMED_BY = "result_sha256"                       # in what a chain wrote: the entry that names a run by its result
WRITTEN_OUT = 12                                     # differences of one kind that are written out; the rest are counted
ABSENT = "(not there)"
EVIDENCE = ROOT / "evidence"


def _runs(n: int) -> tuple[str, ...]:
    return tuple(f"run{k:02d}" for k in range(n))


# The runs of the plan (section 4), in the order of the board: (the row, the step as its directories are named, the
# directory of 17A6, the runs, what the chain wrote beside them). The second die's directory is
# evidence/<step>_<board>; its runs and its files have the names they have for 17A6.
PLAN: tuple[tuple[int, str, str, tuple[str, ...], tuple[str, ...]], ...] = (
    (1, "s1a", "s1a_17A6_2026-11-13", ("run1",), ()),
    (2, "bram_3", "bram_3_17A6", _runs(3), ()),
    (3, "s5_1", "s5_1_17A6", _runs(16), ("candidates.json",)),
    (4, "s5_3", "s5_3_17A6", _runs(8), ("confirmed.json",)),
    (5, "s2_3", "s2_3_17A6_2026-11-23", _runs(5), ("ram_map.json",)),
    (6, "s2_4b", "s2_4b_17A6_2026-11-23", _runs(4), ("srl_map.json",)),
    (7, "s2_5b", "s2_5b_17A6", ("run00",), ()),
    (8, "s3_4_part2", "s3_4_part2_17A6", _runs(2), ("ff_map.json", "rule.json")),
    (9, "bram_10", "bram_10_17A6", _runs(2), ()),
    (10, "bram_8", "bram_8_17A6", _runs(3), ()),
    (11, "bram_17", "bram_17_17A6", ("run00",), ()),
    (12, "bram_14", "bram_14_17A6", ("run05",), ()),
    (13, "s5_5", "s5_5_17A6", ("run00",), ()),
    (14, "s5_4", "s5_4_17A6", ("run08",), ()),
    (15, "bram_13", "bram_13_17A6", ("run00",), ()),
)

POINT = {1: "the same question", 2: "the same verdict of the same judge", 3: "the same records", 4: "the same frames",
         5: "the same status", 6: "the same registers", 7: "the same words from the design"}
POLLS, CONTEXT, DIE = "the polls of a transfer", "the words of U-Boot's own context in the header", "the number of the die"
COUNTER, MOVED = "the design's free-running counter", "whether, how often and where an output of a block RAM moved"
CAPTURED = "the bits of a frame read after a capture that are no place of the table, as the judge counts them"

# What is not held, by its place in a verdict: (the place, whether all that lies under it as well, what it is, the
# sets in which it is so — None: every set).
NOT_HELD: tuple[tuple[str, bool, str, tuple[str, ...] | None], ...] = (
    ("records[].polls", False, POLLS, None),
    ("header.sp", False, CONTEXT, None),
    ("header.r9", False, CONTEXT, None),
    ("pl.die", False, DIE, None),
    ("pl.dna", False, DIE, None),
    ("pl.counter", False, COUNTER, None),                           # the readings themselves, where the judge lists them; what it says of the counter beside (it ran, it stood) is held
    ("pl.counter_first", False, COUNTER, None),
    ("pl.counter_last", False, COUNTER, None),
    ("pl.counter_largest_step", False, COUNTER, None),
    ("memory.states[].counter", False, COUNTER, None),
    ("memory.states[].an_output_moved", True, MOVED, None),
    ("memory.states[].outputs", True, MOVED, None),
    ("memory.an_output_moved_in", False, MOVED, None),
    ("memory.halves_whose_output_moved", True, MOVED, None),
    ("pl.outputs[].events", False, MOVED, None),
    ("pl.outputs[].port_a", False, MOVED, None),
    ("pl.outputs[].port_b", False, MOVED, None),
    ("pl.outputs[].halves_port_a", False, MOVED, None),
    ("pl.outputs[].halves_port_b", False, MOVED, None),
    ("pl.the_state[].reads", False, MOVED, None),                   # the state word: its one bit beside "an output moved" and "the clock is stopped" says the die's number is in
    ("pl.the_state[].an_output_moved", False, MOVED, None),
    ("pl.an_output_moved_in", False, MOVED, None),
    ("records[].frame_sha256", False, CAPTURED, CAPTURES),          # held bit for bit at the places of the table instead: `captured`
    ("finding.bits.untouched", False, CAPTURED, CAPTURES),
    ("finding.bits.changed", False, CAPTURED, CAPTURES),
    ("finding.bits.restless", False, CAPTURED, CAPTURES),
    ("finding.changed", True, CAPTURED, CAPTURES),
    ("finding.restless", True, CAPTURED, CAPTURES),
    ("finding.as_loaded_again.bits_that_differ", False, CAPTURED, CAPTURES),
)

# The point a place of a verdict is held under: the longest of these that fits it. What none fits is held under
# point 2, as what the judge says of the run.
UNDER: tuple[tuple[str, int], ...] = (
    ("params", 1), ("list", 1), ("write_block", 1),
    ("records", 3), ("frames_read", 3),
    ("records[].frame_sha256", 4), ("records[].stream_sha256", 4), ("records[].pad_all_zero", 4), ("records[].survivors", 4),
    ("records[].matches_known", 4), ("frames", 4), ("finding", 4), ("table", 4), ("writes", 4), ("reference_frame", 4), ("criterion", 4),
    ("records[].int_sts", 5), ("records[].int_sts_after", 5), ("records[].int_sts_after_clearing_bit_5", 5),
    ("header.int_sts_initial", 5), ("header.int_sts_final", 5), ("header.status_initial", 5), ("header.status_final", 5),
    ("bit_5", 5), ("init_edges", 5), ("init_edges_before_the_run", 5),
    ("records[].value_read", 6), ("registers", 6), ("registers_held_to", 6), ("registers_beside_s2a", 6),
    ("pl", 7), ("memory", 7),
)

# What the run script recorded of a run, and the point each is held under. A record of 17A6 that has a stop or a
# problem is not one another run is held to (`compare_runs`).
RECORD: tuple[tuple[str, int], ...] = (("went", 2), ("stop", 2), ("problems", 2), ("judge_error", 2), ("return_code", 2), ("console", 2),
                                       ("judge", 2), ("verdict", 2), ("result_words", 3), ("int_sts_afterwards", 5))
# What a run was asked, by the step of its record that has the board's own checksum of it: (what, how the step begins).
ASKED = (("the parameter block", "the parameter block is as intended"), ("the design", "the design in RAM is the file"))
IMAGE_STEP = "the prober in RAM is the checked image"
GIVEN = ("share", "plan", "chain", "cor1")           # what the record says the run was given beside its set


class Refused(Exception):
    """The two cannot be held together at all."""


def text(x) -> str:
    """A value as one line of JSON: two values are the same where their lines are."""
    return json.dumps(x, sort_keys=True)


def brief(x):
    """A value as it is written out: itself, or the beginning of its line where that is long."""
    line = text(x)
    return x if len(line) <= 160 else line[:157] + "..."


def name_of(path: Path) -> str:
    """A path as it is written out: from the root of the tree, where it lies in it."""
    p = Path(path).resolve()
    return str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p)


def differences(a, b, place: str = "", where: str = "") -> list[tuple[str, str, object, object]]:
    """Where two things a judge or a chain wrote are not the same: (the place by its names, the place with the number
    of each entry on the way, the one's, the other's). Two lists of entries of equal length are gone through entry by
    entry; any other two values are one place."""
    if isinstance(a, dict) and isinstance(b, dict):
        out: list[tuple[str, str, object, object]] = []
        for k in list(a) + [k for k in b if k not in a]:
            p, w = (f"{place}.{k}" if place else str(k)), (f"{where}.{k}" if where else str(k))
            if k not in a or k not in b:
                out.append((p, w, a.get(k, ABSENT), b.get(k, ABSENT)))
            else:
                out += differences(a[k], b[k], p, w)
        return out
    if isinstance(a, list) and isinstance(b, list) and a and len(a) == len(b) and all(isinstance(x, dict) for x in a + b):
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in differences(x, y, place + "[]", f"{where}[{i}]")]
    return [] if text(a) == text(b) else [(place, where, a, b)]


def fits(place: str, name: str, below: bool = True) -> bool:
    """Whether a place is the one named or — `below` — lies under it."""
    return place == name or (below and place.startswith((name + ".", name + "[")))


def not_held(place: str, stage: str) -> str | None:
    """What a place of a verdict is, if it is not held in a run of this set."""
    for name, below, what, sets in NOT_HELD:
        if fits(place, name, below) and (sets is None or stage in sets):
            return what
    return None


def point_of(place: str) -> int:
    """The point of the plan a place of a verdict is held under."""
    best = max((name for name, _ in UNDER if fits(place, name)), key=len, default=None)
    return 2 if best is None else dict(UNDER)[best]


def judged(d: Path) -> dict:
    """A stored run taken again: its record, its set, the raw words of its result, and what the judge of the set says
    of them now — given the set kept beside the run or, where none is kept, the set on disk; the share, the plan, the
    start and the word for COR1 its record names; and what the run script hands the judge of that set. A result that
    was read back from the card afterwards lies beside its run (`<run>_recovered`) and is taken from there."""
    d = Path(d)
    try:
        rec = json.loads((d / "run.json").read_text())
    except (OSError, ValueError) as e:
        raise Refused(f"{name_of(d)}: no record of a run can be read there ({type(e).__name__})") from None
    stage = rec.get("stage", "s1a")                      # the first run of all was recorded before runs named their set
    if stage not in s1a_run.STAGES or s1a_run.STAGES[stage].get("taken"):
        raise Refused(f"{name_of(d)}: its record names the set {stage!r}, of which the run script makes no run")
    home = d if (d / "result.bin").is_file() else d.with_name(d.name + "_recovered")
    if not (home / "result.bin").is_file():
        raise Refused(f"{name_of(d)}: the run has no result" + (f": {rec['stop']}" if rec.get("stop") else ""))
    raw = (home / "result.bin").read_bytes()
    if not raw or len(raw) % 4:
        raise Refused(f"{name_of(home)}: the result is {len(raw)} bytes, not whole words")
    kept = [p for p in (d.parent / f"expected_{stage}.json", d.parent / "expected.json") if p.is_file()]
    exp = json.loads((kept[0] if kept else s1a_run.STAGES[stage]["expected"]).read_text())
    if rec.get("share"):                                 # a run of one share of the census: its list, and the word that counts it
        exp = s1a_run.with_share(stage, exp, rec["share"]["index"])
    if stage in s1a_run.PLANS_AT_RUN_TIME:               # the lists are made again from what the run script made them from
        exp = s1a_run.with_plan(stage, exp, (rec.get("plan") or {}).get("share"))
    params = list(exp["params"])
    if rec.get("chain"):
        params[s1a_run.P_START] = f"{int(rec['chain']['start'], 16):08x}"
    if rec.get("cor1"):
        params[s1a_run.P_COR1] = f"{int(rec['cor1']['word'], 16):08x}"
    words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
    verdict = s1a_run.STAGES[stage]["judge"].judge(words, s1a_run.known_for(stage), s1a_run.planned_words(dict(exp, params=params)))
    return {"dir": d, "record": rec, "stage": stage, "words": words, "verdict": json.loads(json.dumps(verdict))}


def said(rec: dict, what: str) -> list | None:
    """The command of the one step of a record that begins so, and the checksum the board answered it with."""
    its = [s for s in rec.get("steps") or [] if str(s.get("what", "")).startswith(what)]
    m = re.search(r"==> ([0-9a-f]{8})", str(its[0].get("reply", ""))) if len(its) == 1 else None
    return [its[0].get("cmd"), m.group(1)] if m else None


def image_of(stage: str) -> dict:
    """The image a run of this set has on the second die: the one the set on disk is of, which must be the plan's."""
    exp = json.loads(s1a_run.STAGES[stage]["expected"].read_text())
    return {"sha256": exp.get("image_sha256"), "step": [f"crc32 {s1a_run.IMG_ADDR:08x} {exp['image_bytes']:x}", exp["image_crc32"]]}


def question(a: dict, b: dict) -> list[dict]:
    """Point 1: where the second die's run was not asked what the run of 17A6 was asked, or had another image than
    the plan names."""
    out: list[dict] = []
    ra, rb = a["record"], b["record"]
    for key in GIVEN:
        if text(ra.get(key)) != text(rb.get(key)):
            out.append({"at": f"the run's record: {key}", "17A6": brief(ra.get(key)), "second": brief(rb.get(key))})
    for name, what in ASKED:
        x, y = said(ra, what), said(rb, what)
        if x is None or x != y:
            out.append({"at": f"{name}, by the board's checksum of it", "17A6": x, "second": y})
    for name in LISTS:
        fa, fb = a["dir"] / name, b["dir"] / name
        x, y = (fa.read_bytes() if fa.is_file() else None), (fb.read_bytes() if fb.is_file() else None)
        if x != y:
            out.append({"at": name, "17A6": ABSENT if x is None else hashlib.sha256(x).hexdigest(), "second": ABSENT if y is None else hashlib.sha256(y).hexdigest()})
    image = image_of(b["stage"])
    if image["sha256"] != IMAGE:
        out.append({"at": "the image the set on disk is of", "the_plan_s": IMAGE, "on_disk": image["sha256"]})
    if said(rb, IMAGE_STEP) != image["step"]:
        out.append({"at": "the image of the second die's run, by the board's checksum of it", "the_plan_s": image["step"], "second": said(rb, IMAGE_STEP)})
    return out


def digest(frame: list[int]) -> str:
    """The digest the judges take of a frame."""
    return hashlib.sha256(b"".join(struct.pack(">I", w) for w in frame)).hexdigest()


def frames_of(run: dict) -> list[list[list[int]]]:
    """The frames of each record of a run, from the raw words of its result — each held to the digest the judge took
    of it, so that what is read here is what the judge read."""
    words, records = run["words"], run["verdict"].get("records") or []
    hdr = words[7] if len(words) > 7 else 0
    if len(words) < 64 or words[3] != len(records) or len(words) != hdr + len(records) * REC:
        raise Refused(f"{name_of(run['dir'])}: the result is not {len(records)} records of {REC} words after a header of {hdr}")
    out = []
    for i, r in enumerate(records):
        rec = words[hdr + i * REC: hdr + (i + 1) * REC]
        frames = [rec[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)] for j in range(len(r.get("frame_sha256") or []))]
        if rec[0] != int(r["far"], 16) or [digest(f) for f in frames] != list(r.get("frame_sha256") or []):
            raise Refused(f"{name_of(run['dir'])}: the frames of record {i} are not found in the result as the judge took them")
        out.append(frames)
    return out


def captured(a: dict, b: dict) -> dict:
    """Point 4 of a run whose frames are read after a capture: every bit in which a frame of the second die's run is
    not the frame of 17A6's, counted apart — at a place of the table, or elsewhere."""
    va = a["verdict"]
    criterion, finding = va.get("criterion") or {}, va.get("finding") or {}
    places = {(int(e["far"], 16), e["word"], e["bit"]) for e in finding.get("follow") or []}
    if not places or criterion.get("places_are_those_of_part_1") is not True or len(places) != criterion.get("places_of_part_1_in_the_frames_read"):
        raise Refused(f"{name_of(a['dir'])}: the run of 17A6 does not name the places of the table in the frames it read")
    out: dict = {"places_of_the_table_in_the_frames_read": len(places), "frames": 0, "frames_that_differ": 0,
                 "bits_that_differ_at_places": 0, "first_at_places": [], "bits_that_differ_elsewhere": 0, "first_elsewhere": []}
    theirs = b["verdict"].get("records") or []
    for i, (xs, ys) in enumerate(zip(frames_of(a), frames_of(b))):
        r = va["records"][i]
        if len(xs) != len(ys) or r["far"] != theirs[i].get("far"):
            continue                                     # not the same record: point 3 has it
        for j, (x, y) in enumerate(zip(xs, ys)):
            out["frames"] += 1
            out["frames_that_differ"] += x != y
            for w, (p, q) in enumerate(zip(x, y)):
                for bit in range(32) if p != q else ():
                    if (p ^ q) >> bit & 1:
                        at = (int(r["far"], 16) + j, w, bit) in places
                        which, first = ("bits_that_differ_at_places", "first_at_places") if at else ("bits_that_differ_elsewhere", "first_elsewhere")
                        out[which] += 1
                        if len(out[first]) < WRITTEN_OUT:
                            out[first].append({"record": i, "state": r.get("state"), "far": f"{int(r['far'], 16) + j:#010x}", "word": w, "bit": bit,
                                               "17A6": p >> bit & 1, "second": q >> bit & 1})
    return out


def die_of(verdict: dict) -> str | None:
    """The number of the die as the design gave it in a run, where its judge sets it down."""
    pl = verdict.get("pl")
    for key in ("die", "dna") if isinstance(pl, dict) else ():
        if isinstance(pl.get(key), str):
            return pl[key]
    return None


def the_die(a: dict, b: dict, named: int | None) -> dict:
    """Section 7: what the two runs say of their dies, and what of it is not as it must be."""
    x, y = die_of(a["verdict"]), die_of(b["verdict"])
    problems: list[str] = []
    if (x is None) != (y is None):
        problems.append("one of the two runs gives the number of its die and the other does not")
    elif y is not None:
        if int(y, 16) == int(x, 16):
            problems.append(f"the second die's run reads {y}, the number of 17A6: the board is 17A6, or the run is one of its own")
        if named is not None and int(y, 16) != named:
            problems.append(f"the second die's run reads {y}; the number the series read before is {named:#x}")
    return {"17A6": x, "second": y, "the_series_read_before": None if named is None else f"{named:#x}",
            "given": y is not None, "problems": problems}


def status_bits(verdict: dict) -> list[int]:
    """The bits of the status that showed in a run and are neither usual nor an error (host/status_seen.py)."""
    return sorted({x["bit"] for part in (status_seen.seen(verdict), status_seen.seen_after(verdict)) for x in part["bits"]})


def held(va: dict, vb: dict, stage: str) -> tuple[dict[int, list[dict]], dict[str, list[dict]]]:
    """Two verdicts of one set held together: (under each point, the places that are held and differ; of each kind
    that is not held, the places that differ)."""
    points: dict[int, list[dict]] = {n: [] for n in POINT}
    aside: dict[str, list[dict]] = {}
    for place, where, x, y in differences(va, vb):
        entry = {"at": where, "17A6": brief(x), "second": brief(y)}
        what = not_held(place, stage)
        if what is None:
            points[point_of(place)].append(entry)
        else:
            aside.setdefault(what, []).append(entry)
    new = [n for n in status_bits(vb) if n not in SHOWN_BY_RUNS_THAT_PASSED]
    if new:
        points[5].append({"at": "the bits of the status beside the usual ones", "second": new,
                          "shown_by_a_stored_run_of_17A6_that_passed": list(SHOWN_BY_RUNS_THAT_PASSED)})
    return points, aside


def compare_runs(stored: Path, second: Path, die: int | None = None) -> dict:
    """A run of the second die held to the stored run of 17A6 of the same set."""
    a, b = judged(stored), judged(second)
    stage = a["stage"]
    if b["stage"] != stage:
        raise Refused(f"the two runs are not of one set: {stage} and {b['stage']}")
    wanted, ra = ("FAIL" if stage in CONTROLS else "PASS"), a["record"]
    if a["verdict"].get("verdict") != wanted or ra.get("judge") != wanted or ra.get("went") is not True or ra.get("stop") or ra.get("problems"):
        raise Refused(f"{name_of(stored)}: not a run of 17A6 another run is held to — a run of {stage} is held to one that went through, "
                      f"was judged {wanted} then and is now, and has no stop and no problem in its record")
    points, aside = held(a["verdict"], b["verdict"], stage)
    points[1] += question(a, b)
    for key, n in RECORD:
        if text(ra.get(key)) != text(b["record"].get(key)):
            points[n].append({"at": f"the run's record: {key}", "17A6": brief(ra.get(key, ABSENT)), "second": brief(b["record"].get(key, ABSENT))})
    after_a_capture = None
    if stage in CAPTURES:
        after_a_capture = captured(a, b)
        if after_a_capture["bits_that_differ_at_places"]:
            points[4].append({"at": "the places of the table, in the frames read after a capture",
                              "bits_that_differ": after_a_capture["bits_that_differ_at_places"], "first": after_a_capture["first_at_places"]})
    die_said = the_die(a, b, die)
    return {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "set": stage, "stored": name_of(stored), "second": name_of(second),
            "holds": not any(points.values()) and not die_said["problems"],
            "verdict": {"17A6": a["verdict"].get("verdict"), "second": b["verdict"].get("verdict"), "wanted": wanted},
            "points": {str(n): {"point": POINT[n], "held": not points[n], "differences": len(points[n]), "first": points[n][:WRITTEN_OUT]} for n in POINT},
            "die": die_said,
            "not_held": {what: {"places_that_differ": len(its), "first": its[:WRITTEN_OUT]} for what, its in sorted(aside.items())},
            "frames_after_a_capture": after_a_capture,
            "image": {"17A6": said(ra, IMAGE_STEP), "second": said(b["record"], IMAGE_STEP), "the_plan_s": IMAGE},
            "status_bits_beside_the_usual": {"17A6": status_bits(a["verdict"]), "second": status_bits(b["verdict"])}}


def compare_made(stored: Path, second: Path) -> dict:
    """What a chain wrote from the runs of the second die held to what the chain of 17A6 wrote: entry for entry, the
    digests that name the runs set aside."""
    try:
        a, b = json.loads(Path(stored).read_text()), json.loads(Path(second).read_text())
    except (OSError, ValueError) as e:
        raise Refused(f"what a chain wrote cannot be read: {type(e).__name__}: {e}") from None
    differ, runs = [], 0
    for place, where, x, y in differences(a, b):
        if place.rsplit(".", 1)[-1] == RUN_NAMED_BY:
            runs += 1
        else:
            differ.append({"at": where, "17A6": brief(x), "second": brief(y)})
    return {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "stored": name_of(stored), "second": name_of(second),
            "what": a.get("schema") if isinstance(a, dict) else None, "holds": not differ, "differences": len(differ), "first": differ[:WRITTEN_OUT],
            "results_named_that_differ": runs}


def one(compare, *given) -> dict:
    """One comparison of the plan. What cannot be held together at all is set down as that, and does not hold."""
    try:
        return compare(*given)
    except Refused as e:
        return {"holds": False, "refused": str(e)}


def compare_all(board: str, second: Path = EVIDENCE) -> dict:
    """The plan as a whole: every run of the second die that is stored, held to its run of 17A6 in the order of the
    board, and what the chains wrote. The number of the die is the one the first run that gives it reads, and every
    later run is held to it (section 7). The plan holds where every run of it is stored and holds, and every file a
    chain wrote is there and the same."""
    rows, die = [], None
    for row, step, theirs, runs, files in PLAN:
        a, b = EVIDENCE / theirs, Path(second) / f"{step}_{board}"
        entry: dict = {"row": row, "17A6": name_of(a), "second": name_of(b), "runs": {}, "made": {}}
        for name in runs:
            r = entry["runs"][name] = one(compare_runs, a / name, b / name, die) if (b / name).exists() else None
            if die is None and r and (r.get("die") or {}).get("given"):
                die = int(r["die"]["second"], 16)
        for name in files:
            entry["made"][name] = one(compare_made, a / name, b / name) if (b / name).exists() else None
        entry["holds"] = all(r is not None and r["holds"] for r in [*entry["runs"].values(), *entry["made"].values()])
        rows.append(entry)
    made = [r for e in rows for r in e["runs"].values()]
    return {"schema": SCHEMA, "schema_version": SCHEMA_VERSION, "board": board, "holds": all(e["holds"] for e in rows),
            "runs": {"planned": len(made), "stored": sum(r is not None for r in made), "hold": sum(bool(r and r["holds"]) for r in made)},
            "die": None if die is None else f"{die:#x}", "rows": rows}


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description="B2: a run of the second die, or what a chain wrote from its runs, held to that of 17A6")
    what = p.add_subparsers(dest="what", required=True)
    for name in ("run", "made"):
        q = what.add_parser(name)
        q.add_argument("--stored", required=True, type=Path, help="the run of 17A6, or the file its chain wrote")
        q.add_argument("--second", required=True, type=Path, help="the run of the second die, or the file its chain wrote")
    what.choices["run"].add_argument("--die", type=lambda x: int(x, 16), default=None, help="the number of the die the series read before (hexadecimal)")
    what.add_parser("all").add_argument("--board", required=True, help="the name of the second board in its directories, as in evidence/<step>_<board>")
    try:
        a = p.parse_args(argv[1:])
    except SystemExit:
        return 2
    try:
        result = compare_all(a.board) if a.what == "all" else compare_runs(a.stored, a.second, a.die) if a.what == "run" else compare_made(a.stored, a.second)
    except Refused as e:
        print(f"REFUSED: {e}")
        return 2
    except Exception as e:                               # noqa: BLE001 — whatever else: not a difference that was found, and not the end in 1
        print(f"REFUSED: the two could not be held together: {type(e).__name__}: {e}")
        return 2
    print(json.dumps(result, indent=1))
    return 0 if result["holds"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
