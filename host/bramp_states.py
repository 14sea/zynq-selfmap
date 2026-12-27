#!/usr/bin/env python3
"""BRAM.16, BRAM.17 and BRAM.14, the write side of block RAM made again: what a run of stage 10 is given —
docs/bram_plan.md, sections 47 to 49 and 53.

    bramp_states.py                 prints the runs: the frames, the cells, the places, and how large each result is

BRAM.13 found that a cell of block RAM does not keep a write whose frame is sent back as it was read (section 44), and
an experiment outside the plan that it keeps one where a certain bit of the frame, which reads one, is sent as zero
(section 47). That bit is no cell: in the project's own table it lies among the bits without a cell between the cells
of two memories. What BRAM.11 built for BRAM.12 to BRAM.14 (host/bramw_states.py) is not changed; this file makes the
steps that follow.

**The stretch.** Two memories that follow one another in the order of the rule (host/bramw_states.py) share their
frames, and in a frame the cells of the one lie below the cells of the other. The bits between the highest cell of the
lower and the lowest of the higher are the *gap*: none is a cell of any memory. Its bits are numbered from the low
end. All of it is read from the table; no address, word or bit is written in this program.

    BRAM.16   **the search**: which bit of the gap, sent other than it reads, lets a cell keep its write. One stretch —
              the pair a third of the way through the order, in the frame of the rule. Run 0: a data cell of the
              memory on the low side. Run 1: one of the memory on the high side. A write for each bit of the gap: the
              cell turned over from what it reads, and that one bit sent other than it reads; every other bit as read.
              Then, where exactly one bit of the gap reads one in the frames the read side stored, a last write with
              that bit sent other and the cell turned once more.
    BRAM.17   **one cell, there and back**: the three runs of BRAM.13 as host/bramw_states.py has them — the clock
              going, the clock stopped, the cell in the second frame of the stream — each write with the place of its
              memory.
    BRAM.14   **the sample**: the fifteen runs of BRAM.14 as host/bramw_states.py has them, the same 480 cells of 120
              memories — each write with the place of its memory.

**The place of a memory** is what the search found for its side of its stretch: the lowest-numbered bit of the gap
with which alone a cell kept its write. The search of BRAM.16 halted at its first write (section 56) and found none;
the search made again, BRAM.18, did (host/bramr_states.py; sections 57 to 62), and it is its product that is read
here (evidence/bram_18_17A6/places.json, as host/bramr_chain.py writes it). A write that turns a cell of the memory
over names that bit of the cell's frame *to be sent other than it reads* — a place of the third kind in the write
block (host/s4_block3.py). A side for which the search found no bit has no place, and no list of BRAM.17 or BRAM.14
can be made: that is said, and nothing is guessed.

**In the search every cell that is turned is named as well**, so that reading C sets it down and the run goes on
whether the write was kept or not; and after its first write nothing that depends on what the memory holds is compared
by the prober. Either answer is a result, and the judge takes it from the frames and from the design.

Nothing here reads a result, and no database is read."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_states as bs  # noqa: E402
import bramw_states as w  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES  # noqa: E402

DESIGN = w.DESIGN
TABLE = w.TABLE
BLOCK_TYPE = w.BLOCK_TYPE
SEARCH, THERE_AND_BACK, SAMPLE = 16, 17, 14
SEARCH_AGAIN = 18                                                     # the search made again (host/bramr_states.py): no step of this file, and the one whose product is read here
STEPS = (SEARCH, THERE_AND_BACK, SAMPLE)
RUNS = {SEARCH: 2, THERE_AND_BACK: 3, SAMPLE: 15}                      # with the stored table; a test holds it
OF_BRAM_11 = {THERE_AND_BACK: 13, SAMPLE: 14}                         # the step of host/bramw_states.py whose runs a step makes again, each write with its place
CONTENT = {SEARCH: bs.LOADED_WITH, THERE_AND_BACK: w.CONTENT[13], SAMPLE: w.CONTENT[14]}
SIDES = ("low", "high")
PLACES = ROOT / "evidence" / "bram_18_17A6" / "places.json"            # the product of the search made again, as host/bramr_chain.py writes it
PLACES_SCHEMA = "bram_18_places"
FRAME = st.FRAME_WORDS
STATES = ("before", "the search")


def kind_of(step: int, index: int) -> str:
    if step not in STEPS or isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < RUNS[step]:
        raise ValueError(f"there is no run {index!r} of BRAM.{step} among the steps made again")
    return f"the search of BRAM.16, the {SIDES[index]} side" if step == SEARCH else f"run {index} of BRAM.{step}, each write with the place of its memory"


def set_name(step: int, index: int) -> str:
    """The sets of BRAM.14 have a name of their own: the sets bram_14_NN of BRAM.11 are still built, and are not run."""
    kind_of(step, index)
    return f"bram_14p_{index:02d}" if step == SAMPLE else f"bram_{step}_{index}"


KINDS = {kind_of(s, k): (s, k) for s in STEPS for k in range(RUNS[s])}
SETS = {set_name(s, k): (s, k) for s in STEPS for k in range(RUNS[s])}
stored_table = w.stored_table


# ---------------------------------------------------------------------------------------------- the stretch
def cells_at(design: dict, table, far: int) -> list[tuple[int, int]]:
    """Every cell the table has in a frame: (its position, 32 x word + bit; the memory it is of), in the frame's order."""
    ram = design["ram"]
    a_memory = ram["words"] * ram["width"]
    out = []
    for h, (frames, _) in enumerate(w.lay_of(design, table)):
        if far in frames:
            out += [(p >> 1 & 0xFFF, h) for p in table[h * a_memory:(h + 1) * a_memory] if p >> 13 == far]
    return sorted(out)


def stretch(design: dict, table, half: int, far: int) -> dict:
    """The stretch of a memory in a frame: the memory it shares it with, on which side it lies, and the gap — the
    positions between the cells of the two, none of them a cell's. Refused where the table does not show such a
    thing."""
    by = w.order(design, table)
    g = by.index(half)
    if g ^ 1 >= len(by):
        raise ValueError(f"memory {half} has none beside it in the order of the rule")
    other = by[g ^ 1]
    at = cells_at(design, table, far)
    mine, theirs = [pos for pos, h in at if h == half], [pos for pos, h in at if h == other]
    if not mine or not theirs:
        raise ValueError(f"the memories {half} and {other} do not both have cells in {far:#010x}")
    if max(mine) < min(theirs):
        side, low, high = "low", max(mine), min(theirs)
    elif max(theirs) < min(mine):
        side, low, high = "high", max(theirs), min(mine)
    else:
        raise ValueError(f"the cells of the memories {half} and {other} in {far:#010x} do not lie one below the other")
    gap = list(range(low + 1, high))
    if not gap or any(low < pos < high for pos, _ in at):
        raise ValueError(f"between the cells of the memories {half} and {other} in {far:#010x} there is no bit, or a cell of a third memory")
    return {"half": half, "with": other, "side": side, "gap": gap}


def stored_places(path: Path = PLACES) -> dict:
    """The search's product as the lists of BRAM.17 and BRAM.14 take it: for each side the number of the bit of the gap
    that is the place of a memory on that side. A product that is none, or that has no place for a side, is refused."""
    said = json.loads(path.read_text())
    return places_from(said)


def places_from(said) -> dict:
    if not isinstance(said, dict) or said.get("schema") != PLACES_SCHEMA or not isinstance(said.get("sides"), dict):
        raise ValueError("what is given is not the product of the search made again (BRAM.18)")
    out = {}
    for side in SIDES:
        k = (said["sides"].get(side) or {}).get("place")
        if isinstance(k, bool) or not isinstance(k, int) or k < 0:
            raise ValueError(f"the search found no bit of the gap that alone lets a cell of the memory on the {side} side keep its write: no list can be made for such a memory")
        out[side] = k
    return out


def place_of(design: dict, table, half: int, far: int, places: dict) -> dict:
    """The place of a memory in a frame: the bit of its stretch's gap that the search found for its side."""
    s = stretch(design, table, half, far)
    k = places[s["side"]]
    if k >= len(s["gap"]):
        raise ValueError(f"the place of the {s['side']} side is bit {k} of the gap; the gap of memory {half} in {far:#010x} has {len(s['gap'])} bits")
    pos = s["gap"][k]
    return {"half": half, "side": s["side"], "number": k, "address": far, "word": pos >> 5, "bit": pos & 31}


# ---------------------------------------------------------------------------------------------- BRAM.16: the search
def cell_of_search(index: int, design: dict, census: dict, table) -> tuple[dict, dict]:
    """The cell of a run of the search by the rule, and its stretch."""
    kind_of(SEARCH, index)
    content = bs.words_of(design, CONTENT[SEARCH])
    lay, by, cols = w.lay_of(design, table), w.order(design, table), w.columns_with_cells(design, census, table)
    p = len(by) // 2 // 3                                              # the pair a third of the way through the order
    pair = by[w.A_PAIR * p:w.A_PAIR * p + w.A_PAIR]
    if len(pair) != w.A_PAIR:
        raise ValueError(f"the design has {len(by)} memories: there is no pair {p}")
    far = w.frame_of(p, frozenset.intersection(*(lay[h][0] for h in pair)), cols)
    both = [stretch(design, table, h, far) for h in pair]
    if sorted(s["side"] for s in both) != sorted(SIDES) or both[0]["gap"] != both[1]["gap"]:
        raise ValueError(f"the memories {pair} do not lie on the two sides of one gap in {far:#010x}")
    s = next(s for s in both if s["side"] == SIDES[index])
    g = by.index(s["half"])
    there = w.cells_in(design, table, s["half"], far, content)
    cell = next(c for c in w.from_on(w.word_of(there, g, lambda c: not c["parity"]), 7 * g) if not c["parity"])
    return dict(cell, site=0), s


def gap_bits(s: dict, frame) -> list[dict]:
    """The bits of a gap, each with what it reads in a frame as the read side stored it (None where no frame is given)."""
    return [{"number": k, "word": pos >> 5, "bit": pos & 31, "reads": None if frame is None else frame[pos >> 5] >> (pos & 31) & 1} for k, pos in enumerate(s["gap"])]


def search_writes(cell: dict, bits: list[dict]) -> list[dict]:
    """The writes of a run of the search in their order: one for each bit of the gap; then, where exactly one of them
    reads one in the stored frame, a last write with that one. Each turns the cell over from what it reads."""
    out = [{"write": k, "number": b["number"], "word": b["word"], "bit": b["bit"], "last": False} for k, b in enumerate(bits)]
    ones = [b for b in bits if b["reads"] == 1]
    if len(ones) == 1:
        out.append({"write": len(out), "number": ones[0]["number"], "word": ones[0]["word"], "bit": ones[0]["bit"], "last": True})
    return out


def search_accesses(design: dict, cell: dict, n_writes: int) -> tuple[list[tuple[int, int, int]], list[dict | None], list[dict]]:
    """The list of accesses of a run of the search — (kind, address, value) an entry, the marks with address 0; for
    every entry that is no mark what the judge has of it — None for a write, else {"state", "after_write", "what",
    "wanted", "if_turned", "compared", ...}: `wanted` what the reading is with the cell as the content has it,
    `if_turned` with the cell standing turned over, both None where nothing is known beforehand; and the states.
    Before the first write every reading that depends on what a memory holds is compared by the prober; after it none
    is."""
    reg, do, show, record = st9.registers(design), design["do"], design["show"], design["record"]
    ram, f = design["ram"], bs.facts(design)
    name = CONTENT[SEARCH]
    k, other = bs.number_of(design, name), bs.control_of(design, name)
    plain, over = w.Hold(design, name), w.Hold(design, name)
    over.turn(cell["cell"])
    out: list[tuple[int, int, int]] = []
    held: list[dict | None] = []
    at = {"state": 0, "write": None}

    def write(name_: str, value: int) -> None:
        out.append((A_WRITE, reg[name_], value)); held.append(None)

    def command(action: str | None, shows: str, low: int = 0) -> None:
        write("COMMAND", (do[action] << 8 if action else 0) | show[shows] << 12 | low)

    def read(name_: str, what: str, wanted, if_turned=None, **more) -> None:
        compared = more.pop("compared", True) and wanted is not None and at["state"] == 0
        out.append((A_EXPECT, reg[name_], wanted) if compared else (A_READ, reg[name_], 0))
        held.append(dict({"state": at["state"], "after_write": at["write"], "what": what, "wanted": wanted,
                          "if_turned": wanted if if_turned is None else if_turned, "compared": compared}, **more))

    def the_record(when: str) -> None:
        command(None, "record", record["events"]); read("OTHER", "the events", None, when=when)
        for port, places in (("A", record["moved_a"]), ("B", record["moved_b"])):
            for x, place in enumerate(places):
                command(None, "record", place); read("OTHER", f"the halves whose port {port} moved", None, port=port, first=32 * x, when=when)

    def the_word() -> None:
        c = cell
        a, b = plain.word(c["half"], c["index"]), over.word(c["half"], c["index"])
        data = ram["data_bits"]
        when = "before the frames" if at["write"] is None else "after a write"
        write("WORD", c["half"] << 16 | c["index"])
        read("DATA", "a word", a & ((1 << data) - 1), b & ((1 << data) - 1), cell=0, when=when)
        read("PARITY", "its parity bits", a >> data, b >> data, cell=0, when=when)
        t = c["port_b"]["t"]
        ab, bb = (bs.word_b(x, t, f[7][c["half"]], data) for x in (a, b))
        write("WORD", 1 << 31 | c["half"] << 16 | t << 12 | c["index"])
        read("DATA", "a word of port B", ab & 0xFF, bb & 0xFF, cell=0, when=when)
        read("PARITY", "its parity bit", ab >> 8, bb >> 8, cell=0, when=when)

    def whole(when: str) -> None:
        a, b = plain.whole(other), over.whole(other)
        command("check", "differed", k)
        read("SIGNATURE", "the signature", a["signature"], b["signature"], when=when)
        read("OTHER", "the words that differ from the content", plain.unlike(), over.unlike(), when=when)
        command("check_b", "differed", k)
        read("SIGNATURE", "the signature through port B", a["signature_b"], b["signature_b"], when=when)
        read("OTHER", "the words of port B that differ from the content", a["unlike_b"], b["unlike_b"], when=when)
        command("check", "differed", bs.number_of(design, other))
        read("OTHER", f"the words that differ from {other}", a["control"], b["control"], when=when, control=other)
        read("COUNT", "the counter", None, when=when)

    def state(s: int, writes: range) -> None:
        at.update(state=s, write=None)
        for entry in writes:
            command("forget", "state")
            out.append(st.mark_write(entry)); held.append(None)
            at["write"] = entry
            command(None, "state"); read("OTHER", "the state", None, when="after a write")
            the_record("after a write")
            the_word()
            command("check", "differed", k)
            read("OTHER", "the words that differ from the content", plain.unlike(), over.unlike(), when="after a write")
            read("COUNT", "the counter", None, when="after a write")
        if s == 0:
            the_word()
        whole("before the frames")
        command("forget", "state")
        read("OTHER", "the state", bs.DIE_READ, compared=False, when="before the frames")
        out.append((A_MARK, 0, MARK_FRAMES)); held.append(None)
        command(None, "state"); read("OTHER", "the state", None, when="after the frames")
        the_record("after the frames")
        whole("after the frames")
        out.append((A_MARK, 0, MARK_END)); held.append(None)

    command(None, "dna_low"); read("OTHER", "the die's number, low", None)
    command(None, "dna_high"); read("OTHER", "the die's number, high", None)
    state(0, range(0))
    state(1, range(n_writes))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out, held, [{"name": STATES[0], "writes": 0}, {"name": STATES[1], "writes": n_writes}]


def plan_of_search(index: int, design: dict, census: dict, table, frames: dict) -> dict:
    """Everything a run of the search is given and held to. `frames`: the frames the read side stored with the
    memories as loaded, address -> words; of them only the frame written is asked, for what the bits of its gap read."""
    kind = kind_of(SEARCH, index)
    cell, s = cell_of_search(index, design, census, table)
    far = cell["address"]
    if far not in frames:
        raise ValueError(f"the read side did not store {far:#010x}: what the bits of the gap read is not known")
    lay = s2_2_shares.layout(census)
    after = s2_2_shares.register_after(lay, far, 0)
    if after != far + 1 or lay["column"].get(after) != lay["column"][far]:
        raise ValueError(f"the address after {far:#010x} is not the next frame of its column")
    bits = gap_bits(s, frames[far])
    todo = search_writes(cell, bits)
    if len(todo) > st.MAX_WRITES:
        raise ValueError(f"the gap has {len(bits)} bits: more writes than a block holds")
    turned = s4_block2.bit_of(cell["word"], cell["bit"])
    words = sorted({b["word"] for b in bits})
    flips = [(far, cell["word"], 1 << cell["bit"])]
    named = [(far, cell["word"], 1 << cell["bit"])]
    other = [(far, word, sum(1 << b["bit"] for b in bits if b["word"] == word)) for word in words]
    with_names = [(far, turned, (turned, s4_block2.bit_of(t["word"], t["bit"]))) for t in todo]
    block = s4_block3.write_block([far], flips, named, other, with_names)
    acc, held, states = search_accesses(design, cell, len(todo))
    if st.n_writes(acc) != len(todo):
        raise ValueError(f"the list of accesses has {st.n_writes(acc)} writes and the write list {len(todo)}")
    rd = w.reads_of(13, 0, design, census, table, [far])               # the column written, whole — as a run of BRAM.13 reads it
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    log = st9.planned_log(acc, design)
    n = st.result_words(len(states), len(rd), len(log), len(todo))
    if n > st.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {n} words; its area holds {st.RESULT_MAX_WORDS}")
    return {"kind": kind, "step": SEARCH, "run": index, "side": SIDES[index], "content": CONTENT[SEARCH], "cells": [cell], "stretch": s, "gap": bits, "search": todo,
            "states": states, "reads": rd, "entries": acc, "held": held, "log": log, "may_write": st9.may_write(acc, design) | s4_block3.PL_WRITE_OTHER,
            "acc": st9.acc_words(acc, design), "writes": len(todo), "write_list": [(far, turned)] * len(todo), "names": [names for _, _, names in with_names],
            "wblk": block, "places": flips, "named": named, "sent_other": other, "write": [{"address": far, "next": after}],
            "hdr": 64 + st.FIXED_BLOCK + 2 * len(log), "records": 2 + 2 * st.REGS + len(states) * len(rd) + st.WRITE_RECORDS * len(todo), "result_words": n}


# ---------------------------------------------------------------------------------------------- BRAM.17 and BRAM.14
def with_places(plan: dict, step: int, index: int, design: dict, table, places: dict) -> dict:
    """A plan of host/bramw_states.py — a run of BRAM.13 or of BRAM.14 — with the place of its memory in every write
    that turns a cell over: the same cells, the same lists of reads and of accesses, the same writes in the same order;
    the write block of the third form, and the run's word of what it may write with the bit for it."""
    cells, fars = plan["cells"], [x["address"] for x in plan["write"]]
    with_names, the_places = [], []
    other: dict[tuple[int, int], int] = {}
    for e, ((far, flip), (n, _)) in enumerate(zip(plan["write_list"], plan["schedule"])):
        if n is None:
            raise ValueError("a write that turns no cell over has no memory, and no place")
        c = cells[n]
        in_second = far != c["address"]                               # the run on the second frame: the cell lies in the frame after the one written
        p = place_of(design, table, c["half"], c["address"], places)
        word = s4_block2.second(p["word"]) if in_second else p["word"]
        name = s4_block2.bit_of(word, p["bit"])
        other[far, word] = other.get((far, word), 0) | 1 << p["bit"]
        with_names.append((far, flip, ((flip,) if in_second else ()) + (name,)))
        the_places.append(dict(p, write=e, memory=c["name"], written_at=far, in_the_second_frame_of_its_stream=in_second))
    if plan["second_frame"]:                                           # as host/bramw_states.py has it: the cell's bit of the second frame may be flipped, and named
        c = cells[0]
        named = [(fars[0], s4_block2.second(c["word"]), 1 << c["bit"])]
    else:
        named = []
    sent_other = [(far, word, mask) for (far, word), mask in sorted(other.items())]
    block = s4_block3.write_block(fars, plan["places"], named, sent_other, with_names)
    return dict(plan, kind=kind_of(step, index), step=step, run=index, of_bram_11=plan["kind"], wblk=block, may_write=plan["may_write"] | s4_block3.PL_WRITE_OTHER,
                names=[names for _, _, names in with_names], named=named, sent_other=sent_other, the_places=the_places, the_search_found=dict(places))


def plan_of(step: int, index: int, design: dict, census: dict, table, frames: dict | None = None, places: dict | None = None) -> dict:
    """Everything a run is given and held to. The search asks the frames the read side stored (`frames`); the two steps
    after it ask what the search found (`places`: for each side the number of the bit of the gap)."""
    kind_of(step, index)
    if step == SEARCH:
        if not isinstance(frames, dict):
            raise ValueError("the search is planned over the frames the read side stored, and none were given")
        return plan_of_search(index, design, census, table, frames)
    if not isinstance(places, dict) or any(isinstance(places.get(s), bool) or not isinstance(places.get(s), int) or places[s] < 0 for s in SIDES):
        raise ValueError(f"BRAM.{step} is planned over what the search made again (BRAM.18) found for each side, and that was not given")
    return with_places(w.plan_of(OF_BRAM_11[step], index, design, census, table), step, index, design, table, places)


def main(argv: list[str]) -> int:
    import bramw_judge
    design, census = json.loads(DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    table = stored_table(design)
    try:
        places = stored_places()
    except (OSError, ValueError) as e:
        places = None
        print(f"the search's product: {e}")
    for step in STEPS:
        for index in range(RUNS[step]):
            if step != SEARCH and places is None:
                print(f"{set_name(step, index)}: not made — the product of the search made again (BRAM.18) is not stored"); continue
            p = plan_of(step, index, design, census, table, frames=bramw_judge.stored_base(CONTENT[step])["frames"] if step == SEARCH else None, places=places)
            print(f"{set_name(step, index)}: {len(p['cells'])} cells, {p['writes']} writes, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, "
                  f"{len(p['states'])} states, may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
            if step == SEARCH:
                c = p["cells"][0]
                print(f"  {c['address']:#010x}: {c['name']} address {c['index']} bit {c['bit_of_word']} (holds {c['loaded']}) at word {c['word']} bit {c['bit']}; the gap: "
                      + ", ".join(f"{b['word']}/{b['bit']}" + ("*" if b["reads"] else "") for b in p["gap"]) + "  (* reads one)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
