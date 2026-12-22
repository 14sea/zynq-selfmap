#!/usr/bin/env python3
"""BRAM.1 to BRAM.4: the runs of the design bram_a, and both lists of a run — docs/bram_plan.md, sections 3, 4, 5 and 11.

    bram_states.py            print what each run would be given (no board, no result)

The design has a block RAM at every site the part has for one (pl/bram_a/design.json), and fills them itself: a state
is one of its 44 contents, written by one command. So a run has several states, as the runs of S2 had. The runs:

    BRAM.1   as loaded; as loaded with the memories' clock stopped; zero; one
                                        over every address of block type 1 the census has, a run for each list of reads
    BRAM.2   d0 to d21, w1 to w18       over the reads that deliver a frame BRAM.1 found candidates in
    BRAM.3   w19                        over every address of block type 1 again
    BRAM.4   w1, the memories in use    over the reads of BRAM.2: the design reads its memories over and over meanwhile

**What holds a state.** There are 2.2 million cells and they cannot be asked through registers one by one, so the
design is asked for what it found itself (pl/bram_a/bram_a_regs.v), before the frames of a state and again after them:

  * the signature of every word of every memory, and how many words differ from the state's content — none;
  * the same against another content: the count must be the number of words in which the two differ, which is not
    zero. A checker that calls everything alike fails here;
  * some words of every site, each read alone through a plain port, at addresses a rule below chooses;
  * whether an output of a memory moved while none was enabled, and the counter.

**An output that moves.** The first run on the board (2026-12-22, evidence/bram_1_17A6; docs/bram_plan.md, section
15) read the memories as the bitstream loaded them and the design said afterwards that an output had moved; every
check of the cells was as before the frames. From then on (section 16) that reading is told and fails nothing — the
plan says which value it would be (`moved`) — and BRAM.1 has a fourth state: as loaded again, with the clock of the
memories stopped over the frames, which the design can be told to do (bit 15 of COMMAND). The runs of BRAM.1 as it was
first planned — three states, an output that moves a failure — keep their sets, their kinds and their judging, for the
run that is stored; no run of them is made again. They are step 0 here, `FIRST`.

All of these are entries that only record what was read (A_READ): the prober compares nothing and the run goes on,
so that a memory a read disturbed is stored whole — the frames with it — and not cut off at the first word. The judge
(host/bram_judge.py) holds every reading to what `wanted` says here.

What a content holds is computed here from the rule the design's description gives (its seed and its rounds) and not
read from a file of the build; a test holds it to the generator of the design and the bench held the design to that.
The prober takes all of it as a list of accesses and knows no content (stage 9). Nothing here reads a result, and
nothing here says where a cell lies."""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
from s2_3_states import A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES, REC  # noqa: E402,F401

DESIGN = ROOT / "pl" / "bram_a" / "design.json"
CANDIDATES = ROOT / "evidence" / "bram_1b_17A6" / "candidates.json"     # what BRAM.1 found, as its chain writes it
BLOCK_TYPE = 1                                                        # the block type whose addresses these runs read
STEPS = (1, 2, 3, 4)
FIRST = 0                                                             # BRAM.1 as it was first planned: three states. One run of it is stored
PLANS = (FIRST,) + STEPS                                              # everything a set is of
NAME = {FIRST: "1", 1: "1b", 2: "2", 3: "3", 4: "4"}                  # what a step's runs and sets are called by
STEP_OF = {FIRST: 1, 1: 1, 2: 2, 3: 3, 4: 4}                          # which step of the stage a run is of
AS_LOADED = "as loaded"
STOPPED = "as loaded, the clock stopped"                              # BRAM.1: the same content, the memories' clock stopped while the frames are read
STOP = 1 << 15                                                        # COMMAND: the clock of the memories is stopped
MOVED, CLOCK_STOPPED, DIE_READ = 1, 2, 4                              # the design's state word: an output moved; the clock is stopped; the die's number is in
UNIFORM = ("zero", "one")
DIGITS, WORD_CONTENTS = 22, 20
DIGIT = tuple(f"d{j}" for j in range(DIGITS))
HASHED = tuple(f"w{m}" for m in range(1, WORD_CONTENTS - 1))          # w1 to w18: which claimant of a number is the cell
CONFIRMS = f"w{WORD_CONTENTS - 1}"                                    # w19: read after the table is committed
IN_USE = "w1"                                                         # BRAM.4: the content the memories are read at, over and over
LOADED_WITH = "w0"
PROBES = 120                                                          # words read alone on each side of the frames of a state: two of each of sixty sites
STATES_A_RUN = {FIRST: 3, 1: 4, 2: 4, 3: 1, 4: 1}                     # fixed, so that every run of a step has one list of accesses in all but its values
MAX_RECORDS = 520                                                     # 4 + three states of 172 reads, or four of 129
READS_A_LIST = {step: min(s2_2_shares.LIST_MAX, (MAX_RECORDS - 4) // n) for step, n in STATES_A_RUN.items()}   # 172, 129, 129, 178, 178
# Where the records begin in a result of each step — the header, the PL block, and a log of the identification and
# every access of the list. The run script knows a result's layout by this number, so it is written out and not
# worked out when this is loaded; a test holds it to the lists made here.
HDR = {FIRST: 4522, 1: 6004, 2: 6002, 3: 1568, 4: 1582}
MAX_WORDS = 262110                                                    # the largest result any set had before these: none of these is larger
RUNS_MAX = {FIRST: 3, 1: 4, 2: 40, 3: 3, 4: 3}                        # sets the run script has for each step; a step that needs more says so
M32 = (1 << 32) - 1


def kind_of(step: int, index: int) -> str:
    """What the run script calls a run: each run is a set of its own, and its kind says which."""
    if step not in PLANS or not 0 <= index < RUNS_MAX[step]:
        raise ValueError(f"there is no set for run {index} of BRAM.{NAME.get(step, step)}")
    return f"run {index} of BRAM.{NAME[step]}"


def set_of(step: int, index: int) -> str:
    kind_of(step, index)
    return f"bram_{NAME[step]}_{index:02d}" if RUNS_MAX[step] > 10 else f"bram_{NAME[step]}_{index}"


KINDS = {kind_of(step, k): (step, k) for step in PLANS for k in range(RUNS_MAX[step])}
SETS = {set_of(step, k): (step, k) for step in PLANS for k in range(RUNS_MAX[step])}


# ---------------------------------------------------------------------------------------------- the contents
def facts(design: dict) -> tuple:
    """What of the design the contents depend on, as one value: (sites, words, width, data bits, seed, rounds, names)."""
    ram = design["ram"]
    a = ram["arithmetic"]
    return (len(ram["sites"]), ram["words"], ram["width"], ram["data_bits"], int(a["seed"], 16),
            tuple((r["turn"], r["down"], int(r["add"], 16)) for r in a["rounds"]), tuple(sorted(ram["contents"].items(), key=lambda kv: kv[1])))


def number_of(design: dict, name: str) -> int:
    """The number the design's COMMAND takes for a content."""
    contents = design["ram"]["contents"]
    if name not in contents:
        raise ValueError(f"the design has no content {name!r}")
    return contents[name]


@lru_cache(maxsize=None)
def _words(f: tuple, name: str) -> tuple[int, ...]:
    n_sites, words, width, _, seed, rounds, names = f
    mask = (1 << width) - 1
    if name == "zero":
        return (0,) * (n_sites * words)
    if name == "one":
        return (mask,) * (n_sites * words)
    if name[0] == "d" and name[1:].isdigit() and int(name[1:]) < DIGITS:
        j = int(name[1:])
        if j < 6:                                                      # a digit that lies in the bit: the same word everywhere
            return (sum((b >> j & 1) << b for b in range(width)),) * (n_sites * words)
        return tuple(mask if ((i >> (j - 6)) if j < 16 else (s >> (j - 16))) & 1 else 0 for s in range(n_sites) for i in range(words))
    if name[0] == "w" and name[1:].isdigit() and int(name[1:]) < WORD_CONTENTS:
        m, out = int(name[1:]), []
        for s in range(n_sites):
            for i in range(words):
                x = (m << 16 | s << 10 | i) ^ seed
                for turn, down, k in rounds:
                    x = (x + ((x << turn | x >> (width - turn)) & mask) + k) & mask
                    x ^= x >> down
                out.append(x)
        return tuple(out)
    raise ValueError(f"there is no content {name!r}")


def words_of(design: dict, name: str) -> tuple[int, ...]:
    """Every word of a content: the word at address i of site s is at s x words + i."""
    number_of(design, name)
    return _words(facts(design), name)


def cell(design: dict, name: str, n: int) -> int:
    """What the cell of number n holds in a content: n = site << 16 | address << 6 | bit."""
    site, index, bit = n >> 16, n >> 6 & 1023, n & 63
    ram = design["ram"]
    if not (0 <= site < len(ram["sites"]) and index < ram["words"] and bit < ram["width"]):
        raise ValueError(f"{n} is no cell's number")
    return words_of(design, name)[site * ram["words"] + index] >> bit & 1


def numbers(design: dict) -> list[int]:
    """The number of every cell of the design."""
    ram = design["ram"]
    return [s << 16 | i << 6 | b for s in range(len(ram["sites"])) for i in range(ram["words"]) for b in range(ram["width"])]


@lru_cache(maxsize=None)
def _signature(f: tuple, name: str) -> int:
    data = f[3]
    s = 0
    for w in _words(f, name):
        s = (((s << 5) | (s >> 27)) + (w & M32) + (w >> data)) & M32
    return s


def signature(design: dict, name: str) -> int:
    """What SIGNATURE reads after a check of memories that hold this content."""
    number_of(design, name)
    return _signature(facts(design), name)


@lru_cache(maxsize=None)
def _differing(f: tuple, name: str, other: str) -> int:
    return sum(a != b for a, b in zip(_words(f, name), _words(f, other)))


def differing(design: dict, name: str, other: str) -> int:
    """How many words a check against `other` counts in memories that hold `name`."""
    number_of(design, name), number_of(design, other)
    return _differing(facts(design), name, other)


def control_of(design: dict, name: str) -> str:
    """The content a state is held against so that the count must not be zero: the next of the design's contents in
    which a word differs."""
    names = [n for n, _ in facts(design)[6]]
    at = names.index(name)
    for other in names[at + 1:] + names[:at]:
        if differing(design, name, other):
            return other
    raise ValueError(f"no content differs from {name}")


def probes(design: dict, name: str, side: int) -> list[tuple[int, int]]:
    """The words read alone on one side of the frames of a state: (site, address), as many of every site as of any
    other, 120 in all whatever the number of sites — so that a list of accesses is as long for a design a test makes
    small as for the design. The rule is arbitrary and fixed: it depends on the content, the side and the site, so
    that the states of a stage ask at many addresses and the two sides of a state at different ones."""
    ram = design["ram"]
    k, n = number_of(design, name), len(ram["sites"])
    return [(j % n, (37 * (j % n) + 101 * k + 577 * side + 331 * (j // n) + 13) % ram["words"]) for j in range(PROBES)]


# ---------------------------------------------------------------------------------------------- the states
def state(name: str, design: dict) -> dict:
    """A state: its content, whether the design fills it in, whether the memories are in use while the frames are
    read, whether their clock is stopped meanwhile, and whether an output that moves is told (and fails nothing) or
    is a reading unlike the plan."""
    if name in (AS_LOADED, STOPPED):
        return {"name": name, "kind": AS_LOADED, "content": LOADED_WITH, "filled": False, "in_use": False, "stopped": name == STOPPED, "moves_told": True}
    number_of(design, name)
    return {"name": name, "kind": "uniform" if name in UNIFORM else "digit" if name in DIGIT else "word", "content": name, "filled": True, "in_use": False,
            "stopped": False, "moves_told": True}


def states_of(step: int, design: dict) -> list[dict]:
    """The states of a step, in the order in which they are run."""
    if step == FIRST:
        return [dict(state(n, design), moves_told=False) for n in (AS_LOADED,) + UNIFORM]
    if step == 1:
        return [state(n, design) for n in (AS_LOADED, STOPPED) + UNIFORM]
    if step == 2:
        return [state(n, design) for n in DIGIT + HASHED]
    if step == 3:
        return [state(CONFIRMS, design)]
    if step == 4:
        return [dict(state(IN_USE, design), name=f"{IN_USE}, in use", in_use=True)]
    raise ValueError(f"there is no step BRAM.{step}")


# ---------------------------------------------------------------------------------------------- the list of accesses
def accesses(states: list[dict], design: dict) -> tuple[list[tuple[int, int, int]], list[dict | None]]:
    """The list of accesses of a run — (kind, address, value) an entry, the marks with address 0 — and, for every
    entry that is no mark, what the judge holds its reading to: None for a write, else {"state", "side", "what",
    "wanted"}, `wanted` None where nothing is known beforehand (the counter, the die's number, a memory in use)."""
    reg, do, show = st9.registers(design), design["do"], design["show"]
    out: list[tuple[int, int, int]] = []
    held: list[dict | None] = []

    def write(name: str, value: int) -> None:
        out.append((A_WRITE, reg[name], value)); held.append(None)

    def read(name: str, t: int, side: int, what: str, wanted, **more) -> None:
        out.append((A_READ, reg[name], 0)); held.append(dict({"state": t, "side": side, "what": what, "wanted": wanted}, **more))

    def command(action: str | None, shows: str, content: str | None = None, stop: bool = False) -> None:
        write("COMMAND", (do[action] << 8 if action else 0) | show[shows] << 12 | (number_of(design, content) if content else 0) | (STOP if stop else 0))

    def checked(t: int, side: int, s: dict, still: bool = True) -> None:
        """The memories held to the state's content, and to another; then some words alone."""
        name = s["content"]
        other = control_of(design, name)
        command("check", "differed", name)
        read("SIGNATURE", t, side, "the signature", signature(design, name) if still else None)
        read("OTHER", t, side, "the words that differ from the state's content", 0 if still else None)
        command("check", "differed", other)
        read("OTHER", t, side, f"the words that differ from {other}", differing(design, name, other) if still else None, control=other)
        read("SIGNATURE", t, side, "the signature again", signature(design, name) if still else None)
        every = words_of(design, name)
        ram = design["ram"]
        for site, index in probes(design, name, side):
            w = every[site * ram["words"] + index]
            write("WORD", site << 16 | index)
            read("DATA", t, side, "a word", w & M32 if still else None, site=site, address=index)
            read("PARITY", t, side, "its parity bits", w >> ram["data_bits"] if still else None, site=site, address=index)

    for t, s in enumerate(states):
        if s["filled"]:
            command("fill", "differed", s["content"])
        checked(t, 0, s)
        if t == 0:                                                     # which die: recorded, held to nothing here
            command(None, "dna_low"); read("OTHER", t, 0, "the die's number, low", None)
            command(None, "dna_high"); read("OTHER", t, 0, "the die's number, high", None)
        command("forget", "state")                                     # the fill and the checks are over: from here an output that moves is said
        read("OTHER", t, 0, "the state", DIE_READ)
        told = {"moved": DIE_READ | MOVED} if s.get("moves_told") else {}   # the reading that says an output moved and nothing else
        if s.get("stopped"):                                           # the memories' clock stands while the frames are read; nothing is begun meanwhile
            command(None, "state", stop=True)
            read("OTHER", t, 0, "the state, the clock stopped", DIE_READ | CLOCK_STOPPED)
        if s["in_use"]:
            command("sweep", "state", s["content"])
            read("COMMAND", t, 0, "the sweep is going", 1 << 16 | do["sweep"] << 8 | show["state"] << 12 | number_of(design, s["content"]))
        read("COUNT", t, 0, "the counter", None)
        out.append((A_MARK, 0, MARK_FRAMES))
        read("COUNT", t, 1, "the counter", None)
        if s["in_use"]:
            command("end", "passes")
            read("OTHER", t, 1, "the passes of the sweep", None)
            command(None, "differed"); read("OTHER", t, 1, "the words the sweep found unlike", None)
            read("SIGNATURE", t, 1, "the signature of the sweep's last pass", None)
            command(None, "state"); read("OTHER", t, 1, "the state", None)
        else:
            if s.get("stopped"):                                       # first as it stands, the clock still stopped; then with the clock going again
                read("OTHER", t, 1, "the state, the clock stopped", DIE_READ | CLOCK_STOPPED, moved=DIE_READ | CLOCK_STOPPED | MOVED)
            command(None, "state")
            read("OTHER", t, 1, "the state", DIE_READ, **told)
        checked(t, 1, s)
        out.append((A_MARK, 0, MARK_END))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out, held


# ---------------------------------------------------------------------------------------------- the lists of reads
def columns(census: dict) -> list[list[int]]:
    """The columns of block type 1, each the list of its addresses, in the census's order."""
    out: list[list[int]] = []
    last = None
    for e in census["entries"]:
        if e["block_type"] != BLOCK_TYPE:
            last = None
            continue
        where = (e["half"], e["row"], e["column"])
        if where != last:
            out.append([])
        out[-1].append(int(e["far"], 16))
        last = where
    return out


def lists_of(reads_by_column: list[list[tuple[int, int]]], limit: int) -> list[list[tuple[int, int]]]:
    """The reads cut into as few lists as hold them, whole columns in their order. How few: the lists filled one after
    another, a column to the next list where it no longer fits. With that many lists they are made about alike in
    length — a column goes to the list in which the reads before it and its own first lie — and where that rule makes a
    list too long (a long column after short ones), they stay as they were filled. (A list left empty by the rule makes
    another too long: fewer lists would hold the reads otherwise, and these are as few as do.)"""
    reads_by_column = [c for c in reads_by_column if c]
    total = sum(len(c) for c in reads_by_column)
    if not total:
        raise ValueError("there is nothing to read")
    if max(len(c) for c in reads_by_column) > limit:
        raise ValueError(f"a column needs more than the {limit} reads a list holds")
    filled: list[list[tuple[int, int]]] = [[]]
    for c in reads_by_column:
        if len(filled[-1]) + len(c) > limit:
            filled.append([])
        filled[-1] = filled[-1] + c
    n = len(filled)
    alike: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    done = 0
    for c in reads_by_column:
        alike[min(n - 1, done * n // total)] += c
        done += len(c)
    return alike if max(len(x) for x in alike) <= limit else filled


def every_read(census: dict) -> list[list[tuple[int, int]]]:
    """Every address of block type 1, a column a list: each read in threes from its first address."""
    cols = columns(census)
    if not cols:
        raise ValueError(f"the census has no address of block type {BLOCK_TYPE}")
    return [s2_2_shares.reads_of(c) for c in cols]


def candidate_reads(census: dict, candidates: dict) -> list[list[tuple[int, int]]]:
    """Those reads that deliver a frame with a candidate, by column."""
    frames = {int(f, 16) for f in candidates["frames_with_candidates"]}
    if not frames:
        raise ValueError("BRAM.1 has no candidate: there is nothing to read the contents over")
    out = [[(far, n) for far, n in col if frames & {far + j for j in range(n)}] for col in every_read(census)]
    if frames - {far + j for col in out for far, n in col for j in range(n)}:
        raise ValueError(f"a frame with candidates is no address of block type {BLOCK_TYPE} of the census")
    return out


def runs(step: int, design: dict, census: dict, candidates: dict | None = None) -> list[dict]:
    """The runs of a step: each its states and its reads. A run of a step has always as many states as any other of
    it, and its list as many reads as leave room for them in a result. A test gives its made-up device, which is
    small, fewer reads a list ("reads_a_run")."""
    states, a_run = states_of(step, design), STATES_A_RUN[step]
    limit = min(design.get("reads_a_run", s2_2_shares.LIST_MAX), READS_A_LIST[step])
    if len(states) % a_run:
        raise ValueError(f"the {len(states)} states of BRAM.{step} are not a whole number of runs of {a_run}")
    if step in (FIRST, 1, 3):
        lists = lists_of(every_read(census), limit)
    elif candidates is None:
        raise ValueError("what BRAM.1 found is not given: there is nothing to read the contents over")
    else:
        lists = lists_of(candidate_reads(census, candidates), limit)
    return [{"states": states[at:at + a_run], "reads": reads} for reads in lists for at in range(0, len(states), a_run)]


def plan(kind: str, share: int | None, design: dict, census: dict, candidates: dict | None = None) -> dict:
    """Everything a run is given and held to: its states, the list of accesses, the list of reads."""
    if kind not in KINDS:
        raise ValueError(f"no run of the kind {kind!r}")
    if share is not None:
        raise ValueError(f"{kind} is one run")
    step, index = KINDS[kind]
    every = runs(step, design, census, candidates)
    if len(every) > RUNS_MAX[step]:
        raise ValueError(f"BRAM.{NAME[step]} needs {len(every)} runs; the run script has sets for {RUNS_MAX[step]}")
    if index >= len(every):
        raise ValueError(f"BRAM.{NAME[step]} has {len(every)} runs, 0 to {len(every) - 1}; {index} is none of them")
    run = every[index]
    entries, held = accesses(run["states"], design)
    log = st9.planned_log(entries, design)
    words = st9.result_words(len(run["states"]), len(run["reads"]), len(log))
    if 64 + st9.FIXED_BLOCK + 2 * len(log) != HDR[step]:
        raise ValueError(f"the records of this run would begin at word {64 + st9.FIXED_BLOCK + 2 * len(log)}; those of BRAM.{NAME[step]} begin at {HDR[step]}")
    if words > MAX_WORDS:
        raise ValueError(f"the result would have {words} words; no set of these has more than {MAX_WORDS}")
    return {"kind": kind, "share": None, "step": STEP_OF[step], "index": index, "of": len(every), "states": run["states"], "reads": run["reads"], "entries": entries,
            "held": held, "log": log, "may_write": st9.may_write(entries, design), "result_words": words}


def main() -> int:
    design, census = json.loads(DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    candidates = json.loads(CANDIDATES.read_text()) if CANDIDATES.is_file() else None
    for step in STEPS:
        if step in (2, 4) and candidates is None:
            print(f"BRAM.{step}: over what BRAM.1 finds, and BRAM.1 has not been stored")
            continue
        every = runs(step, design, census, candidates)
        for k in range(len(every)):
            p = plan(kind_of(step, k), None, design, census, candidates)
            print(f"{set_of(step, k)}: {', '.join(s['name'] for s in p['states'])}: {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state "
                  f"({p['reads'][0][0]:#010x} .. {p['reads'][-1][0] + p['reads'][-1][1] - 1:#010x}), may write {p['may_write']:#010x}, "
                  f"result {p['result_words']} words ({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
