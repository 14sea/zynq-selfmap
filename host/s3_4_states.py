#!/usr/bin/env python3
"""S3.4: what the runs of parts 1 and 2 ask of the probe design s3b, and what they read — docs/s3_plan.md, sections
41 to 44.

    s3_4_states.py                 prints the states of both parts, the lists of a run, and how many runs there are

The design is pl/s3b/design.json: 222 sites of eight flip-flops, the probes, of four kinds; a counter that stands
while STOP is set; a write of CAPTURE is one pulse on the capture primitive; COUNTS counts the operations and the
pulses. **A write of PROBES is one operation** on all 1,776 probes, and a read of it is no probe's value: by position
the OR, the AND and the parity over all sites, and two bits that stay once set. So a state here has what is written
(`word`), what every site then holds (`held`, a byte a site) and what PROBES must then read (`reads`) — three things
that were one in S3.2 and S3.3, where the probes were eight and were read back.

**Part 1, where** (`find`): S3.2's seven states — as loaded, then every probe zero, zero, one, one, zero, zero, a
capture after each — over the census's addresses of block type 0 in S3.2's shares. The accesses of a state are
S3.2's, entry for entry.

**Part 2, which** (`tell`): the states of S3.3, widened. State 0 as loaded; then the words below, **each captured
twice, in two states that follow each other**: every probe zero; code j and its opposite for j = 0 to 10 — in code j
probe p holds bit j of p, its number, 8 s + k; position k one alone at every site, for every k; every probe one; the
initial values written back; **the kinds driven**; every probe zero again. Seventy-one states.
The kinds are driven after the initial values were written back: no site's initial byte is all zero or all one, so
at every site at least one probe changes under it, whichever kind the site is.
The reads of part 2 are those that deliver a frame with a place part 1 found, as its chain writes them; a run holds
as many of them as the result area has room for, and the rest go to the next run.

**What a list is held to.** The two rules of S3.2's list (`s3_2_states.held_to_the_rules`): PROBES is written before
every capture, and the last read before a capture is of the stopped counter. Of part 2 also `told_apart`: over its
captures the 1,776 probes hold 1,776 different series of values, none the opposite of another and none the same
throughout. And every state's `reads` is made here from its `held`, not written beside it.

Nothing here says where a flip-flop lies in configuration memory, and nothing is computed from an address but which
column of the census it lies in (s2_2_shares)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s3_1_states as st31  # noqa: E402
import s3_2_states as st32  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, MARK_END, MARK_FRAMES, RESULT_MAX_WORDS  # noqa: E402,F401
from s3_1_states import CAPTURE_WORD, registers  # noqa: E402,F401

DESIGN = ROOT / "pl" / "s3b" / "design.json"
SITES = 222
POSITIONS = 8                                          # the probes of a site
PROBES = SITES * POSITIONS
CODE_BITS = 11                                         # a probe's number has eleven bits
KINDS = ("FDRE", "FDSE", "FDCE", "FDPE")
DRIVEN = {"FDRE": 0x00, "FDSE": 0xFF, "FDCE": 0x00, "FDPE": 0xFF}   # what the eight of a site hold after the kinds are driven
OPERATIONS = {"BYTE": 0, "CODE": 1, "CODE_N": 2, "INIT": 3, "DRIVE": 4}
READ = {"any_one": 0, "every_one": 8, "parity": 16, "no_operation": 30, "differed": 31}
LEVELS = (0, 1, 0)                                     # part 1: what every probe holds at the captures
CAPTURES_A_WORD = 2                                    # every word is captured twice, in both parts
MAX_STATES = 80                                        # what the stage takes (prober/sm.h)
FIND, WHICH = "find", "tell"                           # the two kinds of run: a share of block type 0; some of the reads of part 1's places.
                                                       # Part 2's is not named "which": that is S3.3's one run, and the run script knows a kind by its name
CANDIDATES = ROOT / "evidence" / "s3_4_part1_17A6" / "candidates.json"   # what part 1 finds, where its chain will write it
CHAIN_OF_PART_1 = CANDIDATES.parent / "chain.json"     # that chain's own file, beside them: its closing has what CTL0 read in its runs
FOUND_BY = "s3_4_candidates"                           # the name part 1's chain gives what it writes
STEP_OF_PART_1 = "s3_4, part 1"                        # and the name it gives itself in its own file


def sites(design: dict) -> list[tuple[str, int]]:
    """Each site's kind and initial byte, in the order of the sites' numbers: from the design's own record. A record
    that does not give 222 sites of eight probes, each of a kind and with an initial byte, is refused."""
    probes = design.get("probes") if isinstance(design, dict) else None
    at = probes.get("at") if isinstance(probes, dict) else None
    if not isinstance(at, list) or len(at) != SITES or probes.get("sites") != SITES or probes.get("count") != PROBES:
        raise ValueError(f"the design's record does not give {SITES} sites of {POSITIONS} probes")
    out: list[tuple[str, int]] = []
    for s, a in enumerate(at):
        if (not isinstance(a, dict) or type(a.get("site")) is not int or a["site"] != s or a.get("primitive") not in KINDS
                or not isinstance(a.get("init"), str) or not re.fullmatch(r"0x[0-9a-f]{2}", a["init"])
                or not isinstance(a.get("cells"), list) or len(a["cells"]) != POSITIONS):
            raise ValueError(f"the design's record does not give site {s} its number, a kind, an initial byte and eight probes")
        out.append((a["primitive"], int(a["init"], 16)))
    return out


def word(operation: str, argument: int = 0) -> int:
    """The word an operation is written as: bits 10 to 8 which, bits 7 to 0 its argument."""
    if (operation not in OPERATIONS or type(argument) is not int or not 0 <= argument < 256
            or (operation in ("CODE", "CODE_N") and argument >= CODE_BITS) or (operation in ("INIT", "DRIVE") and argument)):
        raise ValueError(f"no operation of the design: {operation} {argument!r}")
    return OPERATIONS[operation] << 8 | argument


def held(operation: str, argument: int, design: dict) -> list[int]:
    """What the eight of every site hold after an operation: a byte a site, bit k its probe at position k."""
    word(operation, argument)
    every = sites(design)
    if operation == "BYTE":
        return [argument] * SITES
    if operation in ("CODE", "CODE_N"):
        flip = 0xFF if operation == "CODE_N" else 0
        return [sum(((POSITIONS * s + k) >> argument & 1) << k for k in range(POSITIONS)) ^ flip for s in range(SITES)]
    if operation == "INIT":
        return [init for _, init in every]
    return [DRIVEN[kind] for kind, _ in every]


def reads_of(bytes_held: list[int]) -> int:
    """What PROBES reads when the sites hold these, with neither of the two bits that stay: by position the OR, the
    AND and the parity over all sites."""
    if len(bytes_held) != SITES or any(type(b) is not int or not 0 <= b < 256 for b in bytes_held):
        raise ValueError(f"not a byte for each of {SITES} sites")
    any_one = every_one = parity = 0
    for k in range(POSITIONS):
        column = [b >> k & 1 for b in bytes_held]
        any_one |= int(any(column)) << k
        every_one |= int(all(column)) << k
        parity |= (sum(column) & 1) << k
    return any_one << READ["any_one"] | every_one << READ["every_one"] | parity << READ["parity"]


def _state(name: str, operation: str | None, argument: int, design: dict, **more) -> dict:
    h = [init for _, init in sites(design)] if operation is None else held(operation, argument, design)
    return dict({"name": name, "operation": operation, "argument": argument, "word": None if operation is None else word(operation, argument),
                 "held": h, "reads": reads_of(h), "capture": operation is not None}, **more)


def states_find(design: dict) -> list[dict]:
    """Part 1's seven states: as loaded, and each of the three levels captured twice."""
    out = [_state("as loaded", None, 0, design, level=None, which=None)]
    for which, level in enumerate(LEVELS):
        for n in range(CAPTURES_A_WORD):
            out.append(_state(f"all {'one' if level else 'zero'}{' again' if which == 2 else ''}, capture {n + 1}", "BYTE", 0xFF if level else 0,
                              design, level=level, which=which))
    return out


def captured(design: dict) -> list[dict]:
    """The words part 2 captures, in order, each with what it is."""
    out = [{"name": "all zero", "kind": "level", "operation": "BYTE", "argument": 0}]
    for j in range(CODE_BITS):
        out.append({"name": f"code {j}", "kind": "code", "bit": j, "opposite": False, "operation": "CODE", "argument": j})
        out.append({"name": f"code {j} opposite", "kind": "code", "bit": j, "opposite": True, "operation": "CODE_N", "argument": j})
    out += [{"name": f"position {k} one alone", "kind": "one alone", "position": k, "operation": "BYTE", "argument": 1 << k} for k in range(POSITIONS)]
    out += [{"name": "all one", "kind": "level", "operation": "BYTE", "argument": 0xFF},
            {"name": "the initial values", "kind": "initial", "operation": "INIT", "argument": 0},
            {"name": "the kinds driven", "kind": "driven", "operation": "DRIVE", "argument": 0},
            {"name": "all zero again", "kind": "level", "operation": "BYTE", "argument": 0}]
    return out


def states_which(design: dict) -> list[dict]:
    """Part 2's states: as loaded, and every word in two states that follow each other, a capture in each. `word_of`:
    which of the words a state captures."""
    out = [_state("as loaded", None, 0, design, kind="as loaded", word_of=None)]
    for w, c in enumerate(captured(design)):
        more = {k: v for k, v in c.items() if k not in ("name", "operation", "argument")}
        for n in range(CAPTURES_A_WORD):
            out.append(_state(f"{c['name']}, capture {n + 1}", c["operation"], c["argument"], design, word_of=w, **more))
    return out


def states(kind: str, design: dict) -> list[dict]:
    if kind not in (FIND, WHICH):
        raise ValueError(f"no run of the kind {kind!r}: a run of S3.4 is of the kind {FIND!r} or {WHICH!r}")
    return states_find(design) if kind == FIND else states_which(design)


def told_apart(every: list[dict]) -> None:
    """What the pairing of a bit with a probe rests on, asked of the states themselves and not of how they were made:
    over the captures the probes hold as many different series as there are probes, none the opposite of another and
    none the same throughout. States that do not are refused."""
    at_captures = [s["held"] for s in every if s["capture"]]
    series = [tuple(h[p // POSITIONS] >> (p % POSITIONS) & 1 for h in at_captures) for p in range(PROBES)]
    if any(len(set(s)) < 2 for s in series):
        raise ValueError("the states do not tell the probes apart: a probe holds the same at every capture")
    if len(set(series)) != PROBES:
        raise ValueError("the states do not tell the probes apart: two probes hold the same at every capture")
    if set(series) & {tuple(1 - b for b in s) for s in series}:
        raise ValueError("the states do not tell the probes apart: a probe holds at every capture the opposite of another")


def entries(every: list[dict], design: dict) -> list[tuple[int, int, int]]:
    """The list of accesses of these states: (kind, address, value), a mark with address zero. The accesses of a
    state are S3.2's, entry for entry; where S3.2 wrote the probes' word and held PROBES to the same, the operation's
    word is written and PROBES is held to what the sites then make it read."""
    reg = registers(design)
    out: list[tuple[int, int, int]] = []
    for s, state in enumerate(every):
        if state["reads"] != reads_of(state["held"]) or (state["capture"] and state["word"] != word(state["operation"], state["argument"])):
            raise ValueError(f"state {s} is not held together: its word, what the sites hold and what PROBES reads are not of one operation")
        r = state["reads"]
        if not state["capture"]:
            if s:
                raise ValueError("the state as loaded can only be a run's first: nothing puts the design back as it was loaded")
            out += [(A_EXPECT, reg["PROBES"], r), (A_EXPECT, reg["COUNTS"], 0), (A_READ, reg["COUNT"], 0), (A_READ, reg["COUNT"], 0),
                    (A_WRITE, reg["STOP"], 1), (A_EXPECT, reg["STOP"], 1), (A_READ, reg["COUNT"], 0), (A_READ, reg["COUNT"], 0),
                    (A_MARK, 0, MARK_FRAMES),
                    (A_READ, reg["COUNT"], 0), (A_EXPECT, reg["PROBES"], r)]
        else:
            out += [(A_WRITE, reg["PROBES"], state["word"]), (A_EXPECT, reg["PROBES"], r), (A_READ, reg["COUNT"], 0),
                    (A_WRITE, reg["CAPTURE"], CAPTURE_WORD),
                    (A_EXPECT, reg["PROBES"], r), (A_READ, reg["COUNT"], 0), (A_EXPECT, reg["COUNTS"], s | s << 16),
                    (A_MARK, 0, MARK_FRAMES),
                    (A_EXPECT, reg["PROBES"], r), (A_READ, reg["COUNT"], 0)]
        if s == len(every) - 1:
            out += [(A_WRITE, reg["STOP"], 0), (A_READ, reg["COUNT"], 0), (A_READ, reg["COUNT"], 0)]
        out.append((A_MARK, 0, MARK_END))
    return out


def reads_a_run(kind: str, design: dict) -> int:
    """How many reads a run's list has at most: as many as leave the result — the header, the log of the run's
    accesses, and a record for every read in every state — inside its area; and no more than a list holds."""
    every = states(kind, design)
    n_log = len(st9.planned_log(entries(every, design), design))
    most = s2_2_shares.LIST_MAX
    while most and st9.result_words(len(every), most, n_log) > RESULT_MAX_WORDS:
        most -= 1
    if not most:
        raise ValueError("the result area does not hold one read in every state")
    return most


def found_by_part_1(candidates, design: dict) -> list[tuple[int, int, int, bool, int]]:
    """The places part 1 found, as its chain writes them: (frame address, word, bit, inverted?, what it read as
    loaded). What is no such file, is of another design, or does not agree with itself is refused. How many places
    it has is not asked here: that there are as many as probes is part 1's to show, not the file's to say."""
    def no(why: str):
        return ValueError(f"what part 1 found is not given as its chain writes it: {why}")
    if not isinstance(candidates, dict) or candidates.get("schema") != FOUND_BY:
        raise no("it is no document of that name")
    if not isinstance(design, dict) or not isinstance(design.get("name"), str) or candidates.get("design") != design.get("name"):
        raise no("it is of another design than the run's")
    listed, frames = candidates.get("places"), candidates.get("frames_with_candidates")
    if not isinstance(listed, list) or not listed or not isinstance(frames, dict):
        raise no("it lists no places, or not the frames they lie in")
    out: list[tuple[int, int, int, bool, int]] = []
    for e in listed:
        if (not isinstance(e, dict) or not isinstance(e.get("far"), str) or not re.fullmatch(r"0x[0-9a-f]{8}", e["far"])
                or type(e.get("word")) is not int or type(e.get("bit")) is not int or e["word"] < 0 or not 0 <= e["bit"] < 32
                or type(e.get("inverted")) is not bool or type(e.get("as_loaded")) is not int or e["as_loaded"] not in (0, 1)):
            raise no(f"{e!r} is no place")
        out.append((int(e["far"], 16), e["word"], e["bit"], e["inverted"], e["as_loaded"]))
    if len({p[:3] for p in out}) != len(out):
        raise no("a place is listed twice")
    by_frame: dict[str, int] = {}
    for far, *_ in out:
        by_frame[f"{far:#010x}"] = by_frame.get(f"{far:#010x}", 0) + 1
    if type(candidates.get("candidates")) is not int or any(type(n) is not int for n in frames.values()):
        raise no("its counts are not numbers")           # `true` is equal to one and is no count
    if frames != by_frame or candidates.get("candidates") != len(out):
        raise no("its counts are not those of its places")
    return sorted(out)


def ctl0_in_part_1(chain) -> str:
    """What CTL0 read in the runs in which part 1 found its places, as that chain's own file has it: the one value of
    its closing — the whole word as the device gave it; what a bit of it means is asked nowhere. What is no complete
    chain of part 1, or whose closing has no value, or more than one, or something that is no word, gives none."""
    closing = chain.get("closing") if isinstance(chain, dict) else None
    values = closing.get("ctl0") if isinstance(closing, dict) else None
    if not isinstance(chain, dict) or chain.get("step") != STEP_OF_PART_1 or chain.get("state") != "complete":
        raise ValueError("the chain of part 1 is not given as a complete chain of that part: it has no CTL0 to hold a run to")
    if not isinstance(values, list) or len(values) != 1 or not isinstance(values[0], str) or not re.fullmatch(r"0x[0-9a-f]{8}", values[0]):
        raise ValueError(f"the closing of part 1's chain does not have one value of CTL0: {values!r}")
    return values[0]


def reads_with_places(census: dict, places: list[tuple[int, int, int, bool, int]]) -> list[tuple[int, int]]:
    """Those reads of block type 0, as S2.2 cut them and part 1 made them, that deliver a frame with a place — in
    the census's order. The places of this design lie in many columns (S2.3's and S3.3's lay in one, and their
    `candidate_reads` asks for that). A place in a frame no read of the census delivers is refused."""
    every = [r for share in s2_2_shares.shares(census) for r in share]
    frames = {far for far, *_ in places}
    if not frames <= {far + j for far, n in every for j in range(n)}:
        raise ValueError("a place part 1 found lies in no frame of block type 0 of the census")
    return [(far, n) for far, n in every if frames & {far + j for j in range(n)}]


def shares(kind: str, design: dict, census: dict, candidates=None) -> list[list[tuple[int, int]]]:
    """The reads of each run of a part. Part 1: the census's addresses of block type 0, whole columns, as S2.2 cut
    them. Part 2: the reads of those lists that deliver a frame with a place part 1 found, in their order, as many a
    run as its list may hold. A test gives its made-up device, which is small, fewer reads a run ("reads_a_run")."""
    if not isinstance(design, dict):
        raise ValueError("the design's record is no record: the shares cannot be made")
    limit = design.get("reads_a_run", {}).get(kind) if isinstance(design.get("reads_a_run"), dict) else None
    if limit is None:
        limit = reads_a_run(kind, design)
    if type(limit) is not int or limit < 1:
        raise ValueError(f"{limit!r} reads a run is no number of reads")
    if kind == FIND:
        return s2_2_shares.shares(census, limit)
    its_reads = reads_with_places(census, found_by_part_1(candidates, design))
    return [its_reads[i:i + limit] for i in range(0, len(its_reads), limit)]


def plan(kind: str, share: int | None, design: dict, census: dict, candidates=None) -> dict:
    """Everything a run is given and held to: its states, the list of accesses, the list of reads."""
    its_states = states(kind, design)
    every = shares(kind, design, census, candidates)
    if share is None or type(share) is not int or not 0 <= share < len(every):
        raise ValueError(f"a run of S3.4 of the kind {kind!r} is of one share of {len(every)}: which?")
    reads = every[share]
    if len(its_states) > MAX_STATES:
        raise ValueError(f"{len(its_states)} states; the stage takes {MAX_STATES}")
    if kind == WHICH:
        told_apart(its_states)
    if len(reads) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(reads)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    e = entries(its_states, design)
    st32.held_to_the_rules(e, design)
    if st9.may_write(e, design) != st31.may_write(design):
        raise ValueError("the list writes other registers than the three a run of this design writes")
    log = st9.planned_log(e, design)
    words = st9.result_words(len(its_states), len(reads), len(log))
    if words > RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {RESULT_MAX_WORDS}")
    return {"kind": kind, "share": share, "states": its_states, "reads": reads, "entries": e, "log": log,
            "may_write": st31.may_write(design), "result_words": words}


def main(argv: list[str]) -> int:
    design = json.loads(DESIGN.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    kinds = {A_READ: "read", A_WRITE: "write", A_EXPECT: "must read", A_MARK: "mark"}
    names = {v: k for k, v in registers(design).items()}
    for kind in (FIND, WHICH):
        every = states(kind, design)
        e = entries(every, design)
        log = st9.planned_log(e, design)
        most = reads_a_run(kind, design)
        print(f"{kind}: {len(every)} states, {len(e)} entries, {len(log)} accesses with the prober's own, may write {st9.may_write(e, design):#010x}; "
              f"at most {most} reads a run, a result of {st9.result_words(len(every), most, len(log))} words then"
              + (f"; {len(shares(kind, design, census))} runs" if kind == FIND else ""))
        for s in every:
            print(f"  state: {s['name']:36s} " + ("" if s["word"] is None else f"writes {s['word']:#06x}, ") + f"PROBES must read {s['reads']:#010x}"
                  + ("  capture" if s["capture"] else ""))
        if kind == FIND:
            for k, addr, value in e:
                print(f"  {kinds[k]:9s} {'the frames' if k == A_MARK and value == MARK_FRAMES else 'end of the state' if k == A_MARK else names[addr]:16s}"
                      + ("" if k in (A_READ, A_MARK) else f" {value:#010x}"))
    told_apart(states(WHICH, design))
    print(f"{WHICH}: the states tell the 1,776 probes apart")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
