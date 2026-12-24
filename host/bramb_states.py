#!/usr/bin/env python3
"""BRAM.6 to BRAM.10: the runs of the design bram_b, and both lists of a run — docs/bram_plan.md, sections 23 to 25.

    bramb_states.py           print what each run would be given (no board, no result)

The design has a block RAM of 18 Kb at every site the part has for one (pl/bram_b/design.json) and fills them itself,
as bram_a did; these are the runs of host/bram_states.py made again for it, with what it has more. The runs:

    BRAM.6    as loaded; zero; one                 over every address of block type 1 the census has
    BRAM.7    d0 to d21, and w1 and w2             over the reads that deliver a frame BRAM.6 found candidates in
    BRAM.8    w19                                  over every address of block type 1 again
    BRAM.9    w3, the reads of one part alone      the columns of a row without a candidate; one column with candidates;
                                                   a list of block type 0
    BRAM.9s   w3, the memories in use              over the first list of BRAM.7: the sweep, with the log
    BRAM.10   q; q and a cell more; zero           over the reads of BRAM.7: words the host writes over a content of zero
    BRAM.9e   w3, as BRAM.9                        the first part of BRAM.9 less its last read; that read alone; its second
                                                   part less its last read (section 30: made after BRAM.10)

BRAM.7 has two contents of words after its digits because a run has four states and twenty-two are no whole number
of runs: they make the table of nothing and are held to it when it is made.

**What holds a state** is what held one under bram_a — the signature of every word of every memory and how many
differ from the state's content, the same against another content, words read alone, whether an output moved, the
counter — and through the second port as well:

  * the signature of every word of port B, and how many of them differ from the content as the rule for widths lays
    it into them (pl/bram_b/design.json, "width_b"); the same against the other content;
  * some words read alone through port B, at halves of all four widths;
  * after the frames the record: how many events, which halves' outputs moved, by port, and the log — the first 64
    events, each with the counter, what moved and what the outputs then showed.

**A word the host writes** (BRAM.10): after the fill, the list writes words of its own to the words it names, through
the design's port. What the memories then hold is the content with those words in it, and every check is held to that.

All of these are entries that only record what was read (A_READ): the prober compares nothing and the run goes on.
The judge (host/bramb_judge.py) holds every reading to what `wanted` says here. What a content holds is computed here
from the rule the design's description gives; a test holds it to the generator of the design and the bench held the
design to that. Nothing here reads a result, and nothing here says where a cell lies."""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bram_states as sta  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
from bram_states import candidate_reads, columns, every_read, lists_of  # noqa: E402,F401  (the lists of reads: nothing of them is of a design)
from s2_3_states import A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES, REC  # noqa: E402,F401

DESIGN = ROOT / "pl" / "bram_b" / "design.json"
CANDIDATES = ROOT / "evidence" / "bram_6_17A6" / "candidates.json"      # what BRAM.6 found, as its chain writes it
Q = ROOT / "evidence" / "bram_10_17A6" / "q.json"                       # the words of BRAM.10, as host/bramb_q.py writes them from the table of BRAM.7
BLOCK_TYPE = sta.BLOCK_TYPE
SWEEP = 91                                                            # the run of BRAM.9 with the memories in use: a plan of its own, its list is another
EDGE = 92                                                             # the runs of BRAM.9 with the last read of a column taken away, or alone: a plan made after BRAM.10
STEPS = (6, 7, 8, 9, 10)
PLANS = (6, 7, 8, 9, SWEEP, 10, EDGE)
NAME = {6: "6", 7: "7", 8: "8", 9: "9", SWEEP: "9s", 10: "10", EDGE: "9e"}
STEP_OF = {6: 6, 7: 7, 8: 8, 9: 9, SWEEP: 9, 10: 10, EDGE: 9}
AS_LOADED = sta.AS_LOADED
MOVED, CLOCK_STOPPED, DIE_READ = sta.MOVED, sta.CLOCK_STOPPED, sta.DIE_READ
UNIFORM = sta.UNIFORM
DIGITS, WORD_CONTENTS = 22, 20
BIT_DIGITS, ADDRESS_DIGITS = 5, 10
DIGIT = sta.DIGIT
BESIDE = ("w1", "w2")                                                 # BRAM.7: the two contents of words that fill its last run
CONFIRMS = "w19"                                                      # BRAM.8: read after the table is committed
PARTS = "w3"                                                          # BRAM.9: the content the outputs are watched under
LOADED_WITH = "w0"
Q_NAME, MORE_NAME = "q", "q, a cell more"                             # BRAM.10
PROBES = 120                                                          # words read alone through port A on each side of the frames of a state: one of each of 120 halves
PROBES_B = 40                                                         # and through port B: ten of each width
LOG = 64                                                              # entries of the design's log, all of them read after the frames of a state
PUTS = 1600                                                           # BRAM.10: the words the host writes in a state that has any — as many entries whatever their number
STATES_A_RUN = {6: 3, 7: 4, 8: 1, 9: 1, SWEEP: 1, 10: 3, EDGE: 1}
MAX_RECORDS = sta.MAX_RECORDS                                         # 520: 4 + three states of 172 reads, or four of 129
PART_NAMES = ("the columns of a row that have no candidate", "one column with candidates", "block type 0")   # BRAM.9: what a run reads
EDGE_NAMES = (f"{PART_NAMES[0]}, less their last read", "that last read alone", f"{PART_NAMES[1]}, less its last read")   # BRAM.9e
MAX_WORDS = sta.MAX_WORDS
# Where the records begin in a result of each step — the header, the PL block, and a log of the identification and
# every access of the list. The run script knows a result's layout by this number, so it is written out and not
# worked out when this is loaded; a test holds it to the lists made here.
HDR = {6: 8470, 7: 11266, 8: 2884, 9: 2884, SWEEP: 2898, 10: 34072, EDGE: 2884}
# The reads of a list: as many as a list holds, as leave room for the states in the records of a result, and as leave
# room for those records after a log as long as the step's (BRAM.10: the host's words are 6,400 entries a state).
READS_A_LIST = {step: min(s2_2_shares.LIST_MAX, (MAX_RECORDS - 4) // n, ((MAX_WORDS - HDR[step]) // REC - 4) // n) for step, n in STATES_A_RUN.items()}
RUNS_MAX = {6: 3, 7: 12, 8: 3, 9: 3, SWEEP: 1, 10: 2, EDGE: 3}        # sets the run script has for each step; a step that needs more says so
M32, M36 = (1 << 32) - 1, (1 << 36) - 1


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


def block_type_of(kind) -> int:
    """The block type the list of a run reads: 1, and 0 for the run of BRAM.9 that reads no column of block RAM."""
    return 0 if KINDS.get(kind) == (9, len(PART_NAMES) - 1) else BLOCK_TYPE


# ---------------------------------------------------------------------------------------------- the contents
def facts(design: dict) -> tuple:
    """What of the design the contents depend on, as one value: (halves, words, width, data bits, seed, rounds, names,
    the width of port B of each half)."""
    ram = design["ram"]
    a = ram["arithmetic"]
    return (len(ram["halves"]), ram["words"], ram["width"], ram["data_bits"], int(a["seed"], 16),
            tuple((r["turn"], r["down"], int(r["add"], 16)) for r in a["rounds"]), tuple(sorted(ram["contents"].items(), key=lambda kv: kv[1])),
            tuple(h["width_b"] for h in ram["halves"]))


def number_of(design: dict, name: str) -> int:
    """The number the design's COMMAND takes for a content."""
    contents = design["ram"]["contents"]
    if name not in contents:
        raise ValueError(f"the design has no content {name!r}")
    return contents[name]


@lru_cache(maxsize=None)
def _words(f: tuple, name: str) -> tuple[int, ...]:
    n_halves, words, width, _, seed, rounds, _, _ = f
    mask = (1 << width) - 1
    if name == "zero":
        return (0,) * (n_halves * words)
    if name == "one":
        return (mask,) * (n_halves * words)
    if name[0] == "d" and name[1:].isdigit() and int(name[1:]) < DIGITS:
        j = int(name[1:])
        if j < BIT_DIGITS:                                             # a digit that lies in the bit: the same word everywhere
            return (sum((b >> j & 1) << b for b in range(width)),) * (n_halves * words)
        return tuple(mask if ((i >> (j - BIT_DIGITS)) if j < BIT_DIGITS + ADDRESS_DIGITS else (h >> (j - BIT_DIGITS - ADDRESS_DIGITS))) & 1 else 0
                     for h in range(n_halves) for i in range(words))
    if name[0] == "w" and name[1:].isdigit() and int(name[1:]) < WORD_CONTENTS:
        m, out = int(name[1:]), []
        for h in range(n_halves):
            for i in range(words):
                x = (m << 17 | h << 10 | i) ^ seed
                for turn, down, k in rounds:                           # bram_a's rounds, on 36 bits
                    x = (x + ((x << turn | x >> (36 - turn)) & M36) + k) & M36
                    x ^= x >> down
                out.append((x ^ x >> width) & mask)                    # and the two halves of the 36 added without carry
        return tuple(out)
    raise ValueError(f"there is no content {name!r}")


def words_of(design: dict, name: str) -> tuple[int, ...]:
    """Every word of a content: the word at address i of half h is at h x words + i."""
    number_of(design, name)
    return _words(facts(design), name)


def with_puts(design: dict, every: tuple[int, ...], puts) -> tuple[int, ...]:
    """A content with the host's words written into it, in their order: each (half, address, word)."""
    if not puts:
        return every
    ram = design["ram"]
    out = list(every)
    for half, index, word in puts:
        if not (0 <= half < len(ram["halves"]) and 0 <= index < ram["words"] and 0 <= word < 1 << ram["width"]):
            raise ValueError(f"no word {word:#x} can be written at half {half}, address {index}")
        out[half * ram["words"] + index] = word
    return tuple(out)


def cell(design: dict, name: str, n: int) -> int:
    """What the cell of number n holds in a content: n = half << 15 | address << 5 | bit."""
    half, index, bit = n >> 15, n >> 5 & 1023, n & 31
    ram = design["ram"]
    if not (0 <= half < len(ram["halves"]) and index < ram["words"] and bit < ram["width"]):
        raise ValueError(f"{n} is no cell's number")
    return words_of(design, name)[half * ram["words"] + index] >> bit & 1


def numbers(design: dict) -> list[int]:
    """The number of every cell of the design."""
    ram = design["ram"]
    return [h << 15 | i << 5 | b for h in range(len(ram["halves"])) for i in range(ram["words"]) for b in range(ram["width"])]


def signature_of(every, data: int) -> int:
    """What SIGNATURE reads after a check through port A of memories that hold these words."""
    s, low = 0, (1 << data) - 1
    for w in every:
        s = (((s << 5) | (s >> 27)) + (w & low) + (w >> data)) & M32
    return s


def word_b(w: int, t: int, width: int, data: int = 16) -> int:
    """The word of port B, of this width, that holds data bit t of the word w of port A: its data bits from bit 0 up,
    and at 9 bits its parity bit as bit 8 (the design's description, "width_b")."""
    if width == 9:
        return (w >> (t & 8) & 0xFF) | (w >> (data + (t >> 3)) & 1) << 8
    if width not in (1, 2, 4):
        raise ValueError(f"port B has no width {width}")
    return w >> (t - t % width) & ((1 << width) - 1)


def words_b_of(every, f: tuple):
    """The words of port B in the order a check through it reads them: the halves in their order, the addresses of
    each, and of each word of port A its words of port B from the lowest bit up."""
    n_halves, words, _, data, _, _, _, widths = f
    for h in range(n_halves):
        width = widths[h]
        ts = range(0, data, 8 if width == 9 else width)
        for w in every[h * words:(h + 1) * words]:
            for t in ts:
                yield word_b(w, t, width, data)


def signature_b_of(every, f: tuple) -> int:
    """What SIGNATURE reads after a check through port B."""
    s = 0
    for w in words_b_of(every, f):
        s = (((s << 5) | (s >> 27)) + w) & M32
    return s


def differing_of(every, other) -> int:
    return sum(a != b for a, b in zip(every, other))


def differing_b_of(every, other, f: tuple) -> int:
    """How many words of port B a check through it counts as unlike."""
    n_halves, words, _, data, _, _, _, widths = f
    n = 0
    for h in range(n_halves):
        width = widths[h]
        ts = range(0, data, 8 if width == 9 else width)
        for a, b in zip(every[h * words:(h + 1) * words], other[h * words:(h + 1) * words]):
            if a != b:
                n += sum(word_b(a, t, width, data) != word_b(b, t, width, data) for t in ts)
    return n


@lru_cache(maxsize=None)
def _signature(f: tuple, name: str, through_b: bool) -> int:
    return signature_b_of(_words(f, name), f) if through_b else signature_of(_words(f, name), f[3])


def signature(design: dict, name: str) -> int:
    """What SIGNATURE reads after a check through port A of memories that hold this content."""
    number_of(design, name)
    return _signature(facts(design), name, False)


def signature_b(design: dict, name: str) -> int:
    number_of(design, name)
    return _signature(facts(design), name, True)


@lru_cache(maxsize=None)
def _differing(f: tuple, name: str, other: str, through_b: bool) -> int:
    return differing_b_of(_words(f, name), _words(f, other), f) if through_b else differing_of(_words(f, name), _words(f, other))


def differing(design: dict, name: str, other: str) -> int:
    """How many words a check through port A against `other` counts in memories that hold `name`."""
    number_of(design, name), number_of(design, other)
    return _differing(facts(design), name, other, False)


def differing_b(design: dict, name: str, other: str) -> int:
    number_of(design, name), number_of(design, other)
    return _differing(facts(design), name, other, True)


def control_of(design: dict, name: str) -> str:
    """The content a state is held against so that neither count may be zero: the next of the design's contents in
    which a word differs through port A and a word through port B."""
    names = [n for n, _ in facts(design)[6]]
    at = names.index(name)
    for other in names[at + 1:] + names[:at]:
        if differing(design, name, other) and differing_b(design, name, other):
            return other
    raise ValueError(f"no content differs from {name} through both ports")


def probes(design: dict, name: str, side: int) -> list[tuple[int, int]]:
    """The words read alone through port A on one side of the frames of a state: (half, address), as many of every
    half as of any other, 120 in all whatever the number of halves. The rule is arbitrary and fixed, as bram_a's."""
    ram = design["ram"]
    k, n = number_of(design, name), len(ram["halves"])
    return [(j % n, (37 * (j % n) + 101 * k + 577 * side + 331 * (j // n) + 13) % ram["words"]) for j in range(PROBES)]


def probes_b(design: dict, name: str, side: int) -> list[tuple[int, int, int]]:
    """The words read alone through port B: (half, address, data bit), forty in all, the halves taken seven apart so
    that those of each width are as many as those of any other."""
    ram = design["ram"]
    k, n = number_of(design, name), len(ram["halves"])
    return [((7 * j + k + 3 * side) % n, (41 * j + 59 * k + 211 * side + 5) % ram["words"], (5 * j + 3 * k + 7 * side) % ram["data_bits"]) for j in range(PROBES_B)]


# ---------------------------------------------------------------------------------------------- the states
def state(name: str, design: dict) -> dict:
    """A state: its content, whether the design fills it in, the words the host writes over it, whether the memories
    are in use while the frames are read. An output that moves is told in every state, and fails nothing."""
    if name == AS_LOADED:
        return {"name": name, "kind": AS_LOADED, "content": LOADED_WITH, "filled": False, "in_use": False, "stopped": False, "moves_told": True, "puts": []}
    number_of(design, name)
    return {"name": name, "kind": "uniform" if name in UNIFORM else "digit" if name in DIGIT else "word", "content": name, "filled": True, "in_use": False,
            "stopped": False, "moves_told": True, "puts": []}


def puts_of(q: dict | None, design: dict) -> tuple[list[tuple[int, int, int]], list[tuple[int, int, int]]]:
    """The words of BRAM.10 as its file has them: those of `q`, and those written after them for a cell more."""
    if not isinstance(q, dict) or "q" not in q or "more" not in q:
        raise ValueError("the words of BRAM.10 are not given: there is nothing for the host to write")
    out = []
    for key in ("q", "more"):
        words = [tuple(int(x) for x in w) for w in q[key]]
        if not words or any(len(w) != 3 for w in words):
            raise ValueError(f"the words of BRAM.10 under {key!r} are not (half, address, word) each, or there is none")
        with_puts(design, (0,) * (len(design["ram"]["halves"]) * design["ram"]["words"]), words)
        out.append(words)
    if len(out[0]) + len(out[1]) > PUTS:
        raise ValueError(f"{len(out[0]) + len(out[1])} words to write; a state has room for {PUTS}")
    return out[0], out[1]


def states_of(step: int, design: dict, q: dict | None = None) -> list[dict]:
    """The states of a step, in the order in which they are run."""
    if step == 6:
        return [state(n, design) for n in (AS_LOADED,) + UNIFORM]
    if step == 7:
        return [state(n, design) for n in DIGIT + BESIDE]
    if step == 8:
        return [state(CONFIRMS, design)]
    if step in (9, EDGE):
        return [state(PARTS, design)]
    if step == SWEEP:
        return [dict(state(PARTS, design), name=f"{PARTS}, in use", in_use=True)]
    if step == 10:
        first, more = puts_of(q, design)
        zero = state("zero", design)
        return [dict(zero, name=Q_NAME, kind="written", puts=first), dict(zero, name=MORE_NAME, kind="written", puts=first + more), zero]
    raise ValueError(f"there is no step BRAM.{step}")


# ---------------------------------------------------------------------------------------------- the list of accesses
def accesses(states: list[dict], design: dict) -> tuple[list[tuple[int, int, int]], list[dict | None]]:
    """The list of accesses of a run — (kind, address, value) an entry, the marks with address 0 — and, for every
    entry that is no mark, what the judge holds its reading to: None for a write, else {"state", "side", "what",
    "wanted"}, `wanted` None where nothing is known beforehand."""
    reg, do, show, record = st9.registers(design), design["do"], design["show"], design["record"]
    ram, f = design["ram"], facts(design)
    out: list[tuple[int, int, int]] = []
    held: list[dict | None] = []

    def write(name: str, value: int) -> None:
        out.append((A_WRITE, reg[name], value)); held.append(None)

    def read(name: str, t: int, side: int, what: str, wanted, **more) -> None:
        out.append((A_READ, reg[name], 0)); held.append(dict({"state": t, "side": side, "what": what, "wanted": wanted}, **more))

    def command(action: str | None, shows: str, low: int = 0) -> None:
        write("COMMAND", (do[action] << 8 if action else 0) | show[shows] << 12 | low)

    def checked(t: int, side: int, s: dict) -> None:
        """The memories held to what the state has in them, and to another content, through both ports; then words alone."""
        name = s["content"]
        other = control_of(design, name)
        k, o = number_of(design, name), number_of(design, other)
        if s["puts"]:                                                  # the content with the host's words in it
            every, pure, against = with_puts(design, words_of(design, name), s["puts"]), words_of(design, name), words_of(design, other)
            sig, sig_b = signature_of(every, f[3]), signature_b_of(every, f)
            unlike, unlike_b = differing_of(every, pure), differing_b_of(every, pure, f)
            control, control_b = differing_of(every, against), differing_b_of(every, against, f)
        else:
            every = words_of(design, name)
            sig, sig_b, unlike, unlike_b = signature(design, name), signature_b(design, name), 0, 0
            control, control_b = differing(design, name, other), differing_b(design, name, other)
        command("check", "differed", k)
        read("SIGNATURE", t, side, "the signature", sig)
        read("OTHER", t, side, "the words that differ from the state's content", unlike)
        command("check", "differed", o)
        read("OTHER", t, side, f"the words that differ from {other}", control, control=other)
        read("SIGNATURE", t, side, "the signature again", sig)
        command("check_b", "differed", k)
        read("SIGNATURE", t, side, "the signature through port B", sig_b)
        read("OTHER", t, side, "the words of port B that differ from the state's content", unlike_b)
        command("check_b", "differed", o)
        read("OTHER", t, side, f"the words of port B that differ from {other}", control_b, control=other)
        read("SIGNATURE", t, side, "the signature through port B again", sig_b)
        for half, index in probes(design, name, side):
            w = every[half * ram["words"] + index]
            write("WORD", half << 16 | index)
            read("DATA", t, side, "a word", w & ((1 << ram["data_bits"]) - 1), half=half, address=index)
            read("PARITY", t, side, "its parity bits", w >> ram["data_bits"], half=half, address=index)
        for half, index, bit in probes_b(design, name, side):
            w = word_b(every[half * ram["words"] + index], bit, f[7][half], ram["data_bits"])
            write("WORD", 1 << 31 | half << 16 | bit << 12 | index)
            read("DATA", t, side, "a word of port B", w & 0xFF, half=half, address=index, bit=bit)
            read("PARITY", t, side, "its parity bit", w >> 8, half=half, address=index, bit=bit)

    for t, s in enumerate(states):
        if s["filled"]:
            command("fill", "differed", number_of(design, s["content"]))
        if s["puts"]:                                                  # as many entries whatever their number: the last word is written again
            if len(s["puts"]) > PUTS:
                raise ValueError(f"{len(s['puts'])} words to write; a state has room for {PUTS}")
            for half, index, word in s["puts"] + [s["puts"][-1]] * (PUTS - len(s["puts"])):
                write("WORD", half << 16 | index)
                write("DATA", word & ((1 << ram["data_bits"]) - 1))
                write("PARITY", word >> ram["data_bits"])
                command("put", "differed")
        checked(t, 0, s)
        if t == 0:                                                     # which die: recorded, held to nothing here
            command(None, "dna_low"); read("OTHER", t, 0, "the die's number, low", None)
            command(None, "dna_high"); read("OTHER", t, 0, "the die's number, high", None)
        command("forget", "state")                                     # the fill and the checks are over: from here an output that moves is said
        read("OTHER", t, 0, "the state", DIE_READ)
        command(None, "record", record["events"]); read("OTHER", t, 0, "the events", 0)
        if s["in_use"]:
            command("sweep", "state", number_of(design, s["content"]))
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
            command(None, "state")
            read("OTHER", t, 1, "the state", DIE_READ, moved=DIE_READ | MOVED)
        command(None, "record", record["events"]); read("OTHER", t, 1, "the events", None)
        for port, at in (("A", record["moved_a"]), ("B", record["moved_b"])):
            for x, k in enumerate(at):
                command(None, "record", k); read("OTHER", t, 1, f"the halves whose port {port} moved", None, port=port, first=32 * x)
        command(None, "record", record["logged"]); read("OTHER", t, 1, "the entries of the log", None)
        for e in range(LOG):
            for word, c in sorted(record["log_words"].items(), key=lambda kv: kv[1]):
                command(None, "log", c << 6 | e); read("OTHER", t, 1, "an entry of the log", None, entry=e, word=word)
        checked(t, 1, s)
        out.append((A_MARK, 0, MARK_END))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out, held


# ---------------------------------------------------------------------------------------------- the lists of reads
def part_reads(census: dict, candidates: dict, limit: int) -> list[list[tuple[int, int]]]:
    """BRAM.9: three lists, each the reads of one part alone — the columns of the first row of block type 1 in which
    BRAM.6 found no candidate; the first column in which it found one; and the first reads of block type 0."""
    frames = {int(far, 16) for far in candidates["frames_with_candidates"]}
    cols = columns(census)
    if not frames:
        raise ValueError("BRAM.6 has no candidate: there is no part with memories to read")
    with_one = [c for c in cols if frames & set(c)]
    if not with_one:
        raise ValueError(f"no column of block type {BLOCK_TYPE} of the census has a frame with candidates")
    row = {(e["half"], e["row"]): None for e in census["entries"] if e["block_type"] == BLOCK_TYPE}
    first_row = next(iter(row))
    in_row = {int(e["far"], 16) for e in census["entries"] if e["block_type"] == BLOCK_TYPE and (e["half"], e["row"]) == first_row}
    without = [r for c in cols if set(c) <= in_row and not frames & set(c) for r in s2_2_shares.reads_of(c)]
    if not without:
        raise ValueError("every column of the first row has a candidate: there is no part without memories to read")
    other = s2_2_shares.shares(census, limit)[0]                               # the shares of S2.2 are of block type 0, whatever the census is said to be read at
    out = [without[:limit], s2_2_shares.reads_of(with_one[0])[:limit], other[:limit]]
    return out


def edge_reads(census: dict, candidates: dict, limit: int) -> list[list[tuple[int, int]]]:
    """BRAM.9e: three lists made of the first two of BRAM.9 — the columns without a candidate less their last read;
    that last read alone; and the column with candidates less its last read. The read taken away is one that ends
    with the last frame of a column: a part cut short by what a list holds has none, and no list is made of it."""
    without, with_one, _ = part_reads(census, candidates, limit)
    ends = {c[-1] for c in columns(census)}
    for name, part in zip(PART_NAMES, (without, with_one)):
        if len(part) < 2:
            raise ValueError(f"{name}: one read, and nothing is left of it without its last")
        if part[-1][0] + part[-1][1] - 1 not in ends:
            raise ValueError(f"{name}: the last read of the list does not end with the last frame of a column")
    return [without[:-1], without[-1:], with_one[:-1]]


def runs(step: int, design: dict, census: dict, candidates: dict | None = None) -> list[dict]:
    """The runs of a step: each its states and its reads. `candidates`: what BRAM.6 found; for BRAM.10 the file of
    its words, which has the frames with candidates in it as well."""
    limit = min(design.get("reads_a_run", s2_2_shares.LIST_MAX), READS_A_LIST[step])
    states, a_run = states_of(step, design, candidates if step == 10 else None), STATES_A_RUN[step]
    if len(states) % a_run:
        raise ValueError(f"the {len(states)} states of BRAM.{NAME[step]} are not a whole number of runs of {a_run}")
    if step in (6, 8):
        lists = lists_of(every_read(census), limit)
    elif candidates is None:
        raise ValueError("what BRAM.6 found is not given: there is nothing to read the contents over")
    elif step == 9:
        return [{"states": states, "reads": reads, "part": PART_NAMES[k], "block_type": 0 if k == 2 else BLOCK_TYPE}
                for k, reads in enumerate(part_reads(census, candidates, limit))]
    elif step == EDGE:
        return [{"states": states, "reads": reads, "part": EDGE_NAMES[k], "block_type": BLOCK_TYPE} for k, reads in enumerate(edge_reads(census, candidates, limit))]
    else:
        lists = lists_of(candidate_reads(census, candidates), limit)
        if step == SWEEP:
            lists = lists[:1]
    return [{"states": states[at:at + a_run], "reads": reads, "block_type": BLOCK_TYPE} for reads in lists for at in range(0, len(states), a_run)]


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
    return {"kind": kind, "share": None, "step": STEP_OF[step], "index": index, "of": len(every), "states": run["states"], "reads": run["reads"],
            "block_type": run["block_type"], "part": run.get("part"), "entries": entries, "held": held, "log": log, "may_write": st9.may_write(entries, design),
            "result_words": words}



def main() -> int:
    design, census = json.loads(DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    candidates = json.loads(CANDIDATES.read_text()) if CANDIDATES.is_file() else None
    q = json.loads(Q.read_text()) if Q.is_file() else None
    for step in PLANS:
        given = q if step == 10 else candidates
        if step not in (6, 8) and given is None:
            print(f"BRAM.{NAME[step]}: over what " + ("BRAM.7's table gives, and its words are not stored" if step == 10 else "BRAM.6 finds, and BRAM.6 has not been stored"))
            continue
        every = runs(step, design, census, given)
        for k in range(len(every)):
            p = plan(kind_of(step, k), None, design, census, given)
            print(f"{set_of(step, k)}: {', '.join(s['name'] for s in p['states'])}: {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state "
                  f"({p['reads'][0][0]:#010x} .. {p['reads'][-1][0] + p['reads'][-1][1] - 1:#010x}), may write {p['may_write']:#010x}, "
                  f"result {p['result_words']} words ({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
