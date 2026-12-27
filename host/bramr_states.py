#!/usr/bin/env python3
"""BRAM.18, the search made again: what a run of stage 10 is given — docs/bram_plan.md, sections 57 to 62.

    bramr_states.py                 prints the two runs: the frame, the cell, the gap, and how large each result is

The search of BRAM.16 halted at its first write (section 56): it names no place of the frame after the one written,
and a bit of the gap that keeps what it is sent reads there as well. The search was made again as an experiment
outside the plan (evidence/bram_16r_17A6 on the branch exp/bram-gap; sections 57 to 59), one run for each side, and
its lists are the lists made here: **this file is that experiment's plan moved into host/, function for function.**
No run is made from it: the step takes the experiment's two stored runs (host/bramr_chain.py; section 60.4).

**A run**, one for a side. The search's frame and the search's cell for that side (host/bramp_states.py,
cell_of_search); the thirty-two bits of the gap in an order: the first bit of the gap, then the one that reads one in
the stored frame, then the others as they lie. Two writes for each bit and one more:

    "asked"       the cell turned over from what it reads; the bit sent other than it reads; the same place of the
                  frame after named; every other bit of the two frames as reading B has it
    "sent back"   no cell turned over; the bit sent other than it reads again; the same place of the frame after
                  named; every other bit as reading B has it
    the last      the cell turned over; the bit that reads one sent other than it reads (as zero)

A bit named is set down at reading C and not held; the cell is named in the writes that turn it over. A write sends a
bit *other than reading B has it*, not a value: a bit that reads after its "asked" write as it read before it goes
out other than it reads a second time in its "sent back" write.

Three states: before any write; after the four writes of the two bits that had been asked before; after the other
sixty-one. In each the column written is read whole and the design checks every word of every memory through both
ports; after every write the design reads the cell's word through both ports and counts the words unlike the content.

Nothing here reads a result, and no database is read."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_states as bs  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_states as w  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as s41  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
from bramp_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES  # noqa: E402,F401

STEP = st.SEARCH_AGAIN                                    # 18
RUNS = 2                                                  # one for a side
SIDES = st.SIDES                                          # ("low", "high")
FRAME = st.FRAME
ASKED, SENT_BACK, LAST = "asked", "sent back", "last"
KNOWN_BITS = 2                                            # the bits that had been asked before: the first of the gap, and the one that reads one
STATES = ("before", "the two bits that have been asked before", "the other bits of the gap, and the last write")


def kind_of(side: int) -> str:
    if isinstance(side, bool) or side not in (0, 1):
        raise ValueError(f"there is no run {side!r} of BRAM.{STEP}: a run is of the low side (0) or of the high side (1)")
    return (f"BRAM.{STEP}, the search made again, the {SIDES[side]} side — each bit of the gap asked with the cell turned over and then sent back, "
            "the same place of the frame after named; a last write with the bit that reads one sent other")


def set_name(side: int) -> str:
    kind_of(side)
    return f"bram_{STEP}_{side}"


SETS = {set_name(side): side for side in range(RUNS)}


def order_of(bits: list[dict]) -> tuple[list[dict], dict]:
    """The bits of the gap in the run's order, and the one that reads one in the stored frame: the first bit of the gap,
    then that one, then the others as they lie."""
    ones = [b for b in bits if b["reads"] == 1]
    if len(ones) != 1:
        raise ValueError(f"{len(ones)} bits of the gap read one in the stored frame; the search made again is of a gap in which one does")
    first, one = bits[0], ones[0]
    if first is one:
        raise ValueError("the first bit of the gap is the one that reads one: the two bits that have been asked before are not two")
    return [first, one] + [b for b in bits if b is not first and b is not one], one


def writes_of(bits: list[dict]) -> list[dict]:
    """The writes of a run in their order."""
    order, one = order_of(bits)
    out: list[dict] = []
    for b in order:
        for what in (ASKED, SENT_BACK):
            out.append({"write": len(out), "number": b["number"], "word": b["word"], "bit": b["bit"], "what": what})
    out.append({"write": len(out), "number": one["number"], "word": one["word"], "bit": one["bit"], "what": LAST})
    return out


def parts_of(n_writes: int) -> tuple[int, ...]:
    """How many writes each state begins with."""
    return (0, 2 * KNOWN_BITS, n_writes - 2 * KNOWN_BITS)


def accesses(design: dict, cell: dict, parts: tuple[int, ...], names: tuple[str, ...] = STATES) -> tuple[list[tuple[int, int, int]], list[dict | None], list[dict]]:
    """The list of accesses — host/bramp_states.py's search_accesses with the writes shared out over more states than
    two: (kind, address, value) an entry, the marks with address 0; for every entry that is no mark what the judge has
    of it — None for a write, else {"state", "after_write", "what", "wanted", "if_turned", "compared", ...}: `wanted`
    what the reading is with the cell as the content has it, `if_turned` with the cell standing turned over. Before
    the first write every reading that depends on what a memory holds is compared by the prober; after it none is.
    `parts`: how many writes each state begins with; the first has none, and every other has some."""
    if len(parts) != len(names) or parts[0] != 0 or any(n < 1 for n in parts[1:]):
        raise ValueError("the first state has no write and every other has some")
    reg, do, show, record = st9.registers(design), design["do"], design["show"], design["record"]
    ram, f = design["ram"], bs.facts(design)
    name = st.CONTENT[st.SEARCH]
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
            out.append(s41.mark_write(entry)); held.append(None)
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
    first = 0
    for s, n in enumerate(parts):
        state(s, range(first, first + n))
        first += n
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out, held, [{"name": names[s], "writes": n} for s, n in enumerate(parts)]


def plan(side: int, design: dict, census: dict, table, frames: dict) -> dict:
    """Everything a run of a side is given and held to."""
    if side not in (0, 1):
        raise ValueError("a run is of the low side (0) or of the high side (1)")
    cell, s = st.cell_of_search(side, design, census, table)          # the search's frame, cell and gap, by the search's own rule
    if s["side"] != SIDES[side]:
        raise ValueError(f"the cell the search's rule gives lies on the {s['side']} side")
    far = cell["address"]
    lay = s2_2_shares.layout(census)
    after = s2_2_shares.register_after(lay, far, 0)
    if after != far + 1 or lay["column"].get(after) != lay["column"][far]:
        raise ValueError(f"the address after {far:#010x} is not the next frame of its column")
    if far not in frames or after not in frames:
        raise ValueError(f"the read side did not store {far:#010x} and the frame after it")
    bits = st.gap_bits(s, frames[far])
    if any((b["word"], b["bit"]) == (cell["word"], cell["bit"]) for b in bits):
        raise ValueError("the cell is a bit of the gap")
    todo = writes_of(bits)
    _, one = order_of(bits)
    turned = s4_block2.bit_of(cell["word"], cell["bit"])
    here = lambda t: s4_block2.bit_of(t["word"], t["bit"])               # noqa: E731 — the bit, in the frame written
    there = lambda t: s4_block2.bit_of(FRAME + t["word"], t["bit"])      # noqa: E731 — the same place of the frame after
    words = sorted({b["word"] for b in bits})
    mask = lambda word: sum(1 << b["bit"] for b in bits if b["word"] == word)   # noqa: E731
    flips = [(far, cell["word"], 1 << cell["bit"])]
    named = [(far, cell["word"], 1 << cell["bit"])] + [(far, FRAME + word, mask(word)) for word in words]    # set down at reading C, sent as read
    other = [(far, word, mask(word)) for word in words]                  # the bits of the gap of the frame written: a write may send one of them other than it reads
    with_names = [(far, turned, (turned, here(t), there(t))) if t["what"] == ASKED else
                  (far, s41.FLIP_NONE, (here(t), there(t))) if t["what"] == SENT_BACK else
                  (far, turned, (turned, here(t))) for t in todo]
    block = s4_block3.write_block([far], flips, named, other, with_names)
    parts = parts_of(len(todo))
    acc, held, states = accesses(design, cell, parts)
    if s41.n_writes(acc) != len(todo):
        raise ValueError(f"the list of accesses has {s41.n_writes(acc)} writes and the write list {len(todo)}")
    rd = w.reads_of(13, 0, design, census, table, [far])                 # the column written, whole — as the search reads it
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    log = st9.planned_log(acc, design)
    n = s41.result_words(len(states), len(rd), len(log), len(todo))
    if n > s41.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {n} words; its area holds {s41.RESULT_MAX_WORDS}")
    return {"kind": kind_of(side), "step": STEP, "run": side, "side": SIDES[side], "content": st.CONTENT[st.SEARCH], "cells": [cell], "stretch": s, "gap": bits,
            "search": todo, "the_bit_that_reads_one": one, "order": [t["number"] for t in todo if t["what"] == ASKED], "parts": parts,
            "states": states, "reads": rd, "entries": acc, "held": held, "log": log,
            "may_write": st9.may_write(acc, design) | s4_block3.PL_WRITE_OTHER, "acc": st9.acc_words(acc, design), "writes": len(todo),
            "write_list": [(far, flip) for far, flip, _ in with_names], "names": [names for _, _, names in with_names], "wblk": block, "places": flips, "named": named,
            "sent_other": other, "write": [{"address": far, "next": after}], "hdr": 64 + s41.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * s41.REGS + len(states) * len(rd) + s41.WRITE_RECORDS * len(todo), "result_words": n}


def said_beforehand(p: dict) -> dict:
    """What was said before the two runs were made, each of it a guess (docs/bram_plan.md, section 57.4; the sets of
    the experiment, committed before either run), in the form of the judge's answer. Of the bits that had not been
    asked nothing is said of what each reads once it is asked. Nothing has been added to it since the runs were read
    (section 60.5)."""
    one = p["the_bit_that_reads_one"]["number"]
    return {"kept_with": [one], "the_last_write_kept": True, "the_cell_stands_turned_over_at_the_end": False,
            "the_first_bit_of_the_gap": {"after_it_is_asked": [1, 1], "after_it_is_sent_back": [0, 0]},      # in the frame written, in the frame after
            "the_bit_that_reads_one": {"after_it_is_asked": [1, 1], "after_it_is_sent_back": [1, 1]},
            "bits_not_back": [], "bits_whose_write_is_not_counted": [], "every_reading_of_the_design_agrees_with_the_frames": True,
            "the_cell_reads_other_than_stored_in_each_state": [False, True, False], "bits_other_than_stored_beside_the_cell_in_each_state": [0, 0, 0]}


def main(argv: list[str]) -> int:
    import bramw_judge
    design, census = json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    table = st.stored_table(design)
    frames = bramw_judge.stored_base(st.CONTENT[st.SEARCH])["frames"]
    for side in range(RUNS):
        p = plan(side, design, census, table, frames)
        c = p["cells"][0]
        print(f"{set_name(side)}: {p['writes']} writes, {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads a state, "
              f"{len(p['states'])} states, may write {p['may_write']:#010x}, {p['records']} records, result {p['result_words']} words ({4 * p['result_words']} bytes)")
        print(f"  {c['address']:#010x}: {c['name']} address {c['index']} bit {c['bit_of_word']} (holds {c['loaded']}) at word {c['word']} bit {c['bit']}; the gap, in the run's order: "
              + ", ".join(f"{p['gap'][k]['word']}/{p['gap'][k]['bit']}" + ("*" if p["gap"][k]["reads"] else "") for k in p["order"]) + "  (* reads one)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
