#!/usr/bin/env python3
"""BRAM.16r, the search made again the light way (README.md here): what a run is given, and how its result is read.

Not a program of the plan: it has no tests of the suite and no mutants, and nothing under host/ is changed for it. It
calls the programs of BRAM.15 as they are and makes two things of its own — the lists of a run, and what is said of
its result beyond what the stage's judge holds.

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

Three states: before any write; after the four writes of the two bits that have been asked before; after the other
sixty-one. In each the column written is read whole and the design checks every word of every memory through both
ports; after every write the design reads the cell's word through both ports and counts the words unlike the content.

**How it is read.** By the stage's judge (host/s4_judge.py) — the lists, the block, every stream held to what a write
may be, readings A, B and C, the registers, the status — and, of the experiment, by `rest` below. What fails a run:
it is not the plan made here; reading A of a write is not what reading C of the write before left; the cell does not
read before a write as the writes before left it; a frame before any write is not the stored one; the cell in a
state's frame is not as the writes left it; the registers, an edge of INIT, the counter. What is the run's answer and
fails nothing: which writes were kept, what each bit and the gaps of the two frames read after each write, what the
design read after a write, and where the frames of the two later states are other than stored.

**Which writes count** (docs/bram_plan.md, section 57.3): a write that turns the cell over is an answer only if its
reading B had every bit of the gap as the stored frames have it, in the frame written and in the frame after — and
every such write before it had."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramb_states as bs  # noqa: E402
import bramp_judge  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_states as w  # noqa: E402
import check_word  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as s41  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
import s4_judge as J  # noqa: E402
from bramp_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402
from s5_5_judge import bits_between  # noqa: E402

NAME = "bram_16r"
SIDES = st.SIDES                                          # ("low", "high"): a run is of one
FRAME = J.FRAME
ASKED, SENT_BACK, LAST = "asked", "sent back", "last"
KNOWN_BITS = 2                                            # the bits that have been asked before: the first of the gap, and the one that reads one
STATES = ("before", "the two bits that have been asked before", "the other bits of the gap, and the last write")
LISTED = 16


def stage_of(side: int) -> str:
    """The set whose place in the run script's table a run of the experiment takes: the search's run of that side."""
    return st.set_name(st.SEARCH, side)


def kind_of(side: int) -> str:
    return (f"BRAM.16r, an experiment: the search made again for the {SIDES[side]} side — each bit of the gap asked with the cell turned over and then sent back, "
            "the same place of the frame after named; a last write with the bit that reads one sent other")


def order_of(bits: list[dict]) -> tuple[list[dict], dict]:
    """The bits of the gap in the run's order, and the one that reads one in the stored frame: the first bit of the gap,
    then that one, then the others as they lie."""
    ones = [b for b in bits if b["reads"] == 1]
    if len(ones) != 1:
        raise ValueError(f"{len(ones)} bits of the gap read one in the stored frame; the experiment is of a gap in which one does")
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
    return {"kind": kind_of(side), "step": st.SEARCH, "run": side, "side": SIDES[side], "content": st.CONTENT[st.SEARCH], "cells": [cell], "stretch": s, "gap": bits,
            "search": todo, "the_bit_that_reads_one": one, "order": [t["number"] for t in todo if t["what"] == ASKED], "parts": parts,
            "states": states, "reads": rd, "entries": acc, "held": held, "log": log,
            "may_write": st9.may_write(acc, design) | s4_block3.PL_WRITE_OTHER, "acc": st9.acc_words(acc, design), "writes": len(todo),
            "write_list": [(far, flip) for far, flip, _ in with_names], "names": [names for _, _, names in with_names], "wblk": block, "places": flips, "named": named,
            "sent_other": other, "write": [{"address": far, "next": after}], "hdr": 64 + s41.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * s41.REGS + len(states) * len(rd) + s41.WRITE_RECORDS * len(todo), "result_words": n}


def said_beforehand(p: dict) -> dict:
    """What is said before a run, each of it a guess (README.md here; docs/bram_plan.md, section 57.4), in the form of
    the judge's answer. Of the bits that have not been asked nothing is said of what each reads once it is asked."""
    one = p["the_bit_that_reads_one"]["number"]
    return {"kept_with": [one], "the_last_write_kept": True, "the_cell_stands_turned_over_at_the_end": False,
            "the_first_bit_of_the_gap": {"after_it_is_asked": [1, 1], "after_it_is_sent_back": [0, 0]},      # in the frame written, in the frame after
            "the_bit_that_reads_one": {"after_it_is_asked": [1, 1], "after_it_is_sent_back": [1, 1]},
            "bits_not_back": [], "bits_whose_write_is_not_counted": [], "every_reading_of_the_design_agrees_with_the_frames": True,
            "the_cell_reads_other_than_stored_in_each_state": [False, True, False], "bits_other_than_stored_beside_the_cell_in_each_state": [0, 0, 0]}


def spans(fars: list[int]) -> list[str]:
    """Addresses as runs of consecutive ones."""
    out, fars = [], sorted(fars)
    for k, far in enumerate(fars):
        if k and far == fars[k - 1] + 1:
            out[-1][1] = far
        else:
            out.append([far, far])
    return [f"{a:#010x}" if a == b else f"{a:#010x}..{b:#010x} ({b - a + 1})" for a, b in out]


def gap_value(frame, gap: list[tuple[int, int]]) -> int:
    """The bits of a gap as a frame has them, as one number: the first of them its lowest bit."""
    return sum((frame[wd] >> b & 1) << k for k, (wd, b) in enumerate(gap))


def rest(c: dict, side: int) -> dict:
    """What a run is held to beyond the stage, and the experiment's answer."""
    out, known, par, log, recs = c["out"], c["known"] or {}, c["par"], c["log"], c["recs"]
    status, anomalies, plb, reads, entries, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["writes"]
    bad = out["problems"].append

    # ---- the lists and the block: the experiment's own
    base = known.get("as_stored")
    if not isinstance(base, dict) or not base.get("frames") or base.get("content") != st.CONTENT[st.SEARCH]:
        base = None
        bad(f"the frames the read side stored with the memories holding {st.CONTENT[st.SEARCH]} were not given: neither the plan nor any frame can be held to them")
    p = None
    if not all(k in known for k in ("registers", "ram", "census", "table")):
        bad("the design's record, the census, or the table of BRAM.7 was not given: the run cannot be held to the experiment's plan")
    elif base is not None:
        try:
            p = plan(side, known, known["census"], known["table"], base["frames"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            bad(f"the plan of the experiment cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if p is not None:
        if reads != p["reads"]:
            bad("the list of reads is not the one the experiment has for this side")
        if entries != [(k_, a - PL_BASE if k_ != A_MARK else 0, v) for k_, a, v in p["entries"]]:
            bad("the list of accesses is not the one the experiment has for this side")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != p["wblk"]:
            bad("the write block is not the one the experiment has for this side: its address, the cell, the bits of the gap and the same places of the frame after, the writes in their order")
        if par[19] != p["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the experiment has {p['may_write']:#010x}")
        if par[J.P_WRITES] != p["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the experiment makes {p['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(p["states"]) and len(log) == len(p["log"])
                 and len(recs) == p["records"] and all(r["code"] == 0 for r in recs))
    cell = p["cells"][0] if p else None
    far = cell["address"] if p else None
    after = p["write"][0]["next"] if p else None
    gap = [(b["word"], b["bit"]) for b in p["gap"]] if p else []
    stored_gap = [gap_value(base["frames"][f], gap) for f in (far, after)] if p else None
    hexes = lambda values: [f"{v:#010x}" for v in values]                # noqa: E731

    # ---- the writes, from the frames: what each left of the cell, of its bit, and of the gaps of the two frames
    rows: list[dict] = []
    stands = False                                        # whether the cell stands turned over from what the content loads it with
    stood_after: dict[int | None, bool] = {None: False}   # after each write, by its entry; None: before any
    last_c = [list(base["frames"][f]) for f in (far, after)] if p else [None, None]
    if p is not None:
        if whole and (len(writes) != p["writes"] or any(not w_.get("whole") for w_ in writes)):
            bad(f"the run made {sum(1 for w_ in writes if w_.get('whole'))} whole write(s); the experiment makes {p['writes']}")
        for w_ in writes:
            entry = w_["entry"]
            t = p["search"][entry] if entry < len(p["search"]) else None
            flip = None if t is None or t["what"] == SENT_BACK else {"word": cell["word"], "bit": cell["bit"]}
            if t is None or int(w_["address"], 16) != far or w_["flip"] != flip:
                bad(f"write {entry} is at {w_['address']} and turns over {w_['flip']}; the experiment has no such write there"); continue
            row = {"write": entry, "what": t["what"], "bit_of_the_gap": t["number"], "word": t["word"], "bit": t["bit"], "state": w_["state"], "records": list(w_["records"]),
                   "whole": bool(w_.get("whole")), "the_stream_is_what_a_write_may_be": w_.get("stream_is_the_plan_s")}
            got = {}
            for k_, name in zip(w_["records"][:2] + w_["records"][3:4], "ABC"):
                if recs[k_]["own"] == 0 and len(recs[k_]["frames"]) == J.WS_FRAMES:
                    got[name] = recs[k_]["frames"]
            if "A" in got:
                for j, f in enumerate((far, after)):
                    differ = bits_between(got["A"][j], last_c[j])
                    if differ:
                        bad(f"write {entry}: reading A (record {w_['records'][0]}) has {f:#010x} other than "
                            + ("the read side stored it" if not rows else "reading C of the write before left it")
                            + f" in {len(differ)} bit(s), word {differ[0][0]} bit {differ[0][1]} the first")
            at_ = lambda frame: frame[t["word"]] >> t["bit"] & 1            # noqa: E731,B023 — the write's bit in a frame
            if "B" in got:
                gb = [gap_value(got["B"][j], gap) for j in (0, 1)]
                row["the_gap"] = {"read_before": hexes(gb)}                 # of the frame written, of the frame after: the first bit of the gap the lowest
                row["the_gap_as_stored_before"] = gb == stored_gap
                row["the_bit"] = {"read_before": [at_(got["B"][0]), at_(got["B"][1])]}
                before = bramp_judge.cell_bit(got["B"][0], cell)
                row["the_cell"] = {"read_before": before}
                sent = recs[w_["records"][2]].get("stream") if len(w_["records"]) > 2 else None
                if sent:
                    data = sent[J.WS_DATA:J.WS_DATA + J.WS_FRAMES * FRAME]
                    row["the_gap"]["sent"] = hexes([gap_value(data[:FRAME], gap), gap_value(data[FRAME:], gap)])
                    row["the_bit"]["sent"] = [at_(data[:FRAME]), at_(data[FRAME:])]
                    row["the_cell"]["sent"] = bramp_judge.cell_bit(data[:FRAME], cell)
                if before != cell["bit_before"] ^ int(stands):
                    bad(f"write {entry}: the cell's bit reads {before} before it; by the table, the content and the writes before, it is {cell['bit_before'] ^ int(stands)}")
                if "C" in got:
                    gc = [gap_value(got["C"][j], gap) for j in (0, 1)]
                    now = bramp_judge.cell_bit(got["C"][0], cell)
                    row["the_gap"]["read_after"] = hexes(gc)
                    row["the_gap_as_stored_after"] = gc == stored_gap
                    row["the_bit"]["read_after"] = [at_(got["C"][0]), at_(got["C"][1])]
                    row["the_cell"]["read_after"] = now
                    if t["what"] != SENT_BACK:
                        row["kept"] = now != before
                    row["bits_of_the_gap_that_read_other_after"] = {"of_the_frame_written": [k for k in range(len(gap)) if (gb[0] ^ gc[0]) >> k & 1],
                                                                    "of_the_frame_after": [k for k in range(len(gap)) if (gb[1] ^ gc[1]) >> k & 1]}
                    row["reading_c_other_than_reading_b"] = [{"frame": "the one written" if j == 0 else "the one after it", "word": wd, "bit": b_}
                                                             for j in (0, 1) for wd, b_ in bits_between(got["C"][j], got["B"][j])][:LISTED]
                    stands = now != cell["bit_before"]
                    last_c = [list(got["C"][0]), list(got["C"][1])]
                elif w_.get("whole"):
                    bad(f"write {entry}: its readings are not there to be taken")
            elif w_.get("whole"):
                bad(f"write {entry}: its readings are not there to be taken")
            stood_after[entry] = stands
            row["the_cell_then_stands_turned_over"] = stands
            rows.append(row)
    counted = True                                        # section 57.3: a write that turns the cell over is an answer only if it, and every one before it, was asked with the gap as stored
    for row in rows:
        if row["what"] == SENT_BACK:
            continue
        counted = counted and row.get("the_gap_as_stored_before") is True and "kept" in row
        row["counted"] = counted

    # ---- the design from its own side: every reading again from the log, beside what the frames say. Before any write a reading
    #      that is otherwise fails the run; after a write it is set down, and fails nothing
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    unlike: list[dict] = []
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    design_said: dict[int, dict] = {}
    if p is not None:
        made = [(k_, a, v, h) for (k_, a, v), h in zip(p["entries"], p["held"]) if k_ != A_MARK]
        counter: list[int] = []
        held_n = stood = moved = 0
        die: dict = {}
        data_bits = known["ram"]["data_bits"]
        bit, b = cell["bit_of_word"], cell["port_b"]
        for at in range(1, min(len(log), len(made) + 1)):
            k_, a, _, h = made[at - 1]
            if (log[at][0] & ~3, bool(log[at][0] & 1)) != (a, k_ == A_WRITE):
                break                                     # the log is not the list from here on: the stage's judge has said so
            if h is None:
                continue
            v, what = log[at][1], h["what"]
            if h["after_write"] is not None and h["after_write"] not in stood_after:
                continue                                  # a reading after a write whose frames are not there: nothing to hold it to
            turned = stood_after[h["after_write"]]         # every reading follows the write it is listed after, and no other write comes before it
            wanted = h["if_turned"] if turned else h["wanted"]
            if wanted is not None:
                held_n += 1
                if v != wanted:
                    unlike.append({"access": at, "state": h["state"], "after_write": h["after_write"], "what": what, "when": h.get("when"), "reads": f"{v:#x}",
                                   "by_the_frames": f"{wanted:#x}", "the_cell_stands_turned_over": turned})
                    if h["state"] == 0:
                        bad(f"PL access {at} (state 0, before any write): {what} reads {v:#x}; with the content it is {wanted:#x}")
            if what == "the counter":
                if counter and v == counter[-1]:
                    stood += 1
                    bad(f"PL access {at}: the counter read {v:#010x} twice running: the design's clock did not go on")
                elif counter and (v - counter[-1]) % 2 ** 32 > bramp_judge.COUNTER_STEP_MAX:
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {v:#010x}, more than {bramp_judge.COUNTER_STEP_MAX} on: the design began again, or its clock is not the one it had")
                counter.append(v)
            elif what.startswith("the die's number"):
                die["low" if what.endswith("low") else "high"] = v
            elif what.startswith("the state"):
                moved += int(bool(v & bs.MOVED))
            elif h.get("when") == "after a write" and h["after_write"] is not None:
                d = design_said.setdefault(h["after_write"], {})
                if what == "a word" and bit < data_bits:
                    d["A"] = v >> bit & 1
                elif what == "its parity bits" and bit >= data_bits:
                    d["A"] = v >> (bit - data_bits) & 1
                elif b["shows"] and (what, b["register"]) in (("a word of port B", "DATA"), ("its parity bit", "PARITY")):
                    d["B"] = v >> b["bit"] & 1
                elif what == "the words that differ from the content":
                    d["words_unlike_the_content"] = v
        pl.update(readings_held_to_the_frames=held_n, readings_unlike_the_frames=len(unlike), die=f"{die['high'] << 32 | die['low']:#017x}" if len(die) == 2 else None,
                  counter_readings=len(counter), counter_stood=stood, an_output_moved_in=moved)
        for row in rows:
            d = design_said.get(row["write"], {})
            turned_now = row["the_cell_then_stands_turned_over"]
            row["the_design_read"] = {"port_a": d.get("A"), "port_b": d.get("B") if b["shows"] else None, "words_unlike_the_content": d.get("words_unlike_the_content")}
            row["the_design_agrees"] = (d.get("A") == cell["loaded"] ^ int(turned_now) and (not b["shows"] or d.get("B") == cell["loaded"] ^ int(turned_now))
                                        and d.get("words_unlike_the_content") == int(turned_now))
    out["pl"] = pl

    # ---- the five registers, and the words the run was given for three of them
    registers = J.registers_of(c["seen"], bad, whole)
    out["registers"] = registers
    under, in_s4_0 = known.get("registers_under_s2a"), known.get("cor1_in_s4_0")
    if not isinstance(under, dict) or any(not isinstance(under.get(name), str) for name in ("IDCODE", "CTL0", "STAT", "COR0")) or not isinstance(in_s4_0, str):
        bad("what the registers read in S3.0 and S4.0 was not given: the words a write is held to cannot be held to anything")
    else:
        held_to = {"IDCODE": under["IDCODE"], "CTL0": under["CTL0"], "COR1": in_s4_0}
        for name, k_, mask in (("IDCODE", J.P_IDCODE, J.ID_MASK), ("CTL0", J.P_CTL0, 0xFFFFFFFF), ("COR1", J.P_COR1, 0xFFFFFFFF)):
            if par[k_] != int(held_to[name], 16) & mask:
                bad(f"the {name} word the run was given is {par[k_]:08x}; what was read before is {held_to[name]}")
            for value in registers[name]["values"]:
                if int(value, 16) != int(held_to[name], 16):
                    bad(f"{name} reads {value}; it read {held_to[name]} before")
        if int(in_s4_0, 16) >> 8 & 1 or any(int(value, 16) >> 8 & 1 for value in registers["COR1"]["values"]):
            bad("RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made (docs/s4_plan.md, section 5)")
        out["registers_held_to"] = held_to

    # ---- the frames of the three states: before the writes they are the stored ones; in a later state the cell is as the writes left
    #      it, and where anything else is other than stored is the answer
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    said_of: list[dict] = []
    if base is not None and p is not None:
        number = {x: k for k, x in enumerate(gap)}
        first = 0
        last_write = {}                                   # the last write before each state's frames
        for s, n in enumerate(p["parts"]):
            first += n
            last_write[s] = first - 1 if first else None
        for k in sorted(by_state):
            places: dict[tuple[int, int], list[int]] = {}
            for f, frame in sorted(by_state[k].items()):
                if f not in base["frames"]:
                    bad(f"state {k}: the read side did not store {f:#010x}"); continue
                for x in bits_between(frame, base["frames"][f]):
                    places.setdefault(x, []).append(f)
            n_bits = sum(len(v) for v in places.values())
            if k == 0 and places:
                bad(f"state 0: before any write {n_bits} bit(s) read other than the read side stored them, word {min(places)[0]} bit {min(places)[1]} of {min(places[min(places)]):#010x} the first")
            turned_there = far in places.get((cell["word"], cell["bit"]), [])
            if k in last_write and last_write[k] in stood_after and far in by_state[k] and turned_there != stood_after[last_write[k]]:
                bad(f"state {k}: the cell reads {'other than' if turned_there else 'as'} the read side stored it; the writes before the state's frames left it "
                    f"{'turned over' if stood_after[last_write[k]] else 'as stored'}")
            said_of.append({"state": k, "frames_read": len(by_state[k]), "bits_other_than_stored": n_bits, "the_cell_reads_other_than_stored": turned_there,
                            "bits_other_than_stored_beside_the_cell": n_bits - int(turned_there),
                            "places": [{"word": wd, "bit": b_, "of_the_gap": number.get((wd, b_)), "frames": len(v), "which": spans(v)[:LISTED]}
                                       for (wd, b_), v in sorted(places.items()) if (wd, b_) != (cell["word"], cell["bit"]) or v != [far]][:LISTED]})
            if set(by_state[k]) != {f + j for f, m in reads for j in range(m)} and whole:
                bad(f"state {k}: the frames read are not those of the list")
    if whole and len(by_state) != c["n_states"]:
        bad(f"frames were read cleanly in {len(by_state)} state(s); the run has {c['n_states']}")
    out["frames"] = {"states_read": len(by_state), "frames_a_state": sum(m for _, m in reads), "held_to": None if base is None else {"content": base["content"], "from": base["from"]},
                     "by_state": said_of}

    # ---- the status words: an edge of INIT; bit 5, held to what the map of the check bits says of the frames each record read (told, and fails nothing)
    stood_before = c["status_words"][0][2] & J.INIT_EDGES
    edges = [(i, what, sts) for i, what, sts in c["status_words"] if sts & J.INIT_EDGES & ~stood_before]
    out["init_edges"] = [{"record": i, "where": what, "int_sts": f"{sts:08x}"} for i, what, sts in edges[:LISTED]]
    if stood_before:
        bad(f"INT_STS before the run ({c['status_words'][0][2]:08x}) already records an edge of INIT (bits {stood_before:#x}): an edge after a write cannot be seen in it")
    if edges:
        bad(f"an edge of INIT is recorded in INT_STS ({edges[0][2]:08x}, {edges[0][1]}, record {edges[0][0]}) that was not there before the run")
    try:
        check = check_word.Check(known["check_word"])
        shown = out["bit_5"]["shown_after_records"]
        reading = {r["i"] for r in recs if r["kind"] == 0 and r["op"] < 0x100} | {k_ for w_ in writes for k_ in w_["records"][:2] + w_["records"][3:4]}
        by_read = {i: check.raises(recs[i]["frames"]) for i in sorted(reading) if i < len(recs) and recs[i]["own"] == 0 and recs[i]["frames"]}
        out["bit_5"]["by_the_frames_read"] = {"records": len(by_read), "not_as_they_say": [i for i, says in by_read.items() if says is not None and says != (i in shown)][:64],
                                              "nothing_said_of": [i for i, says in by_read.items() if says is None][:64]}
        out["bit_5"]["shown_after_a_record_that_read_no_frame"] = sorted(set(shown) - set(by_read))
    except (ValueError, KeyError, TypeError):
        out["bit_5"]["by_the_frames_read"] = None

    # ---- the answer: bit by bit, and together
    asked = {row["bit_of_the_gap"]: row for row in rows if row["what"] == ASKED}
    back = {row["bit_of_the_gap"]: row for row in rows if row["what"] == SENT_BACK}
    last = next((row for row in rows if row["what"] == LAST), None)
    order = p["order"] if p else []
    stored_of = lambda k: [base["frames"][f][p["gap"][k]["word"]] >> p["gap"][k]["bit"] & 1 for f in (far, after)]     # noqa: E731 — a bit of the gap in the two stored frames
    bits: list[dict] = []
    for k in order:
        b_ = p["gap"][k]
        a_, s_ = asked.get(k, {}), back.get(k, {})
        line = {"bit_of_the_gap": k, "word": b_["word"], "bit": b_["bit"], "reads_in_the_stored_frame": b_["reads"]}
        if "the_bit" in a_:
            line["asked"] = {"write": a_["write"], "counted": a_.get("counted"), "kept": a_.get("kept"), "the_cell": a_.get("the_cell"), **a_["the_bit"],
                             "the_gap": a_["the_gap"], "the_design_read": a_.get("the_design_read"), "the_design_agrees": a_.get("the_design_agrees")}
        if "the_bit" in s_:
            line["sent_back"] = {"write": s_["write"], **s_["the_bit"], "the_gap": s_["the_gap"], "the_gap_as_stored_after": s_.get("the_gap_as_stored_after"),
                                 "the_design_read": s_.get("the_design_read"), "the_design_agrees": s_.get("the_design_agrees")}
        r0, r1 = a_.get("the_bit", {}), s_.get("the_bit", {})
        if "read_after" in r0:
            line["keeps_what_it_is_sent"] = r0["read_after"][0] != r0["read_before"][0]
            line["shows_in_the_frame_after"] = r0["read_after"][1] != r0["read_before"][1]
        if "read_after" in r1:
            line["reads_after_it_is_sent_back_as_stored"] = r1["read_after"] == stored_of(k)
        bits.append(line)
    reads_of = lambda k: {"after_it_is_asked": asked.get(k, {}).get("the_bit", {}).get("read_after"),       # noqa: E731
                          "after_it_is_sent_back": back.get(k, {}).get("the_bit", {}).get("read_after")}
    kept_with = sorted(k for k, row in asked.items() if row.get("counted") and row.get("kept"))
    of = {x["state"]: x for x in said_of}
    n_states = len(p["states"]) if p else 0
    first_k, one_k = (order[0], p["the_bit_that_reads_one"]["number"]) if p else (None, None)
    answer = {"kept_with": kept_with, "the_last_write_kept": None if last is None or not last.get("counted") else last.get("kept"),
              "the_cell_stands_turned_over_at_the_end": stands,
              "the_first_bit_of_the_gap": reads_of(first_k), "the_bit_that_reads_one": reads_of(one_k),
              "bits_not_back": [k for k in order if back.get(k, {}).get("the_bit", {}).get("read_after") not in (None, stored_of(k))],
              "bits_whose_write_is_not_counted": [k for k in order if k in asked and not asked[k].get("counted")],
              "every_reading_of_the_design_agrees_with_the_frames": None if p is None or not whole else not unlike,
              "the_cell_reads_other_than_stored_in_each_state": [of[k]["the_cell_reads_other_than_stored"] if k in of else None for k in range(n_states)],
              "bits_other_than_stored_beside_the_cell_in_each_state": [of[k]["bits_other_than_stored_beside_the_cell"] if k in of else None for k in range(n_states)]}
    said = said_beforehand(p) if p else None
    every = bool(p) and whole and len(asked) == len(back) == len(p["gap"]) and last is not None
    if whole and p is not None and not every:
        bad(f"{len(asked)} of the {len(p['gap'])} bits of the gap have the readings of their write that asked, {len(back)} of the write that sent back")
    counted_all = every and not answer["bits_whose_write_is_not_counted"] and bool(last.get("counted"))
    ones = [b_["number"] for b_ in p["gap"] if b_["reads"] == 1] if p else []
    out["table"] = rows
    out["bits"] = bits
    out["experiment"] = dict(answer, name="BRAM.16r", side=SIDES[side], bits_of_the_gap=len(gap), bits_asked=len(asked), bits_sent_back=len(back),
                             writes_with_their_readings=sum(1 for row in rows if "read_after" in row.get("the_bit", {})), writes_planned=p["writes"] if p else None,
                             every_bit_asked_and_counted=counted_all,
                             bits_that_keep_what_they_are_sent=[x["bit_of_the_gap"] for x in bits if x.get("keeps_what_it_is_sent")],
                             bits_that_show_in_the_frame_after=[x["bit_of_the_gap"] for x in bits if x.get("shows_in_the_frame_after")],
                             writes_after_which_the_design_does_not_agree_with_the_frames=[row["write"] for row in rows if row.get("the_design_agrees") is False][:64],
                             the_design_s_readings_unlike_the_frames=unlike[:64], said_beforehand=said, as_said=bool(every and answer == said),
                             # the answer as the search's chain sets a side down in its product (host/bramp_chain.py, close): a place only where every bit was
                             # asked and counted and one alone lets the cell keep its write. Nothing takes it from here: docs/bram_plan.md, section 57.9, point 6
                             as_a_side_of_the_search_s_product={"place": kept_with[0] if counted_all and len(kept_with) == 1 else None, "kept_with": kept_with,
                                                                "bits_of_the_gap": len(gap), "bits_of_the_gap_that_read_one": ones,
                                                                "the_cell_stands_turned_over_at_the_end": stands})
    out["run"] = {"step": "BRAM.16r", "kind": kind_of(side), "experiment": True, "side": SIDES[side], "content": st.CONTENT[st.SEARCH],
                  "states": [s["name"] for s in p["states"]] if p else None, "went_through": whole,
                  "written": [{"address": f"{far:#010x}", "address_after": f"{after:#010x}"}] if p else [], "writes": p["writes"] if p else None,
                  "what_it_cannot_show": "what any bit of the gap is; how far a bit reaches beyond the frame written and the frame after, but at the three points where the column is read; "
                                         "anything of two bits of the gap sent other together; whether a cell keeps a write, or the design can write a memory, while a bit stands other "
                                         "than it read, but for the one write that asks it; whether the second frame of a stream is written; anything of a frame the run does not read"}
    if status != 1:
        code = status & 0xFF
        bad(f"the run did not complete: status {status:#x}"
            + (f" ({J.WRITE_CODES[code]})" if status & 0xF00 == 0xB00 and code in J.WRITE_CODES else
               f" ({J.MARK_STOP})" if status == 0xB00 | J.C_W_MARK else
               f" ({J.PL_CODES[code]})" if status & 0xF00 == 0xA00 and code in J.PL_CODES else ""))
    if anomalies and status == 1:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int], side: int) -> dict:
    if isinstance(known, dict) and isinstance(known.get("census"), dict):       # as host/bramp_judge.py's judge_run has it: the reads are of block type 1
        known = dict(known, census=dict(known["census"], block_type_read=st.BLOCK_TYPE))
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: rest(c, side))


class Layout(bramp_judge.Layout):
    """What the run script asks of the judge of a set: the form of a result, and the judging."""

    def __init__(self, side: int, log_accesses: int) -> None:
        super().__init__(st.SEARCH, side)
        self.side = side
        self.KIND = kind_of(side)
        self.LOG_ACCESSES = log_accesses
        self.HDR = 64 + 16 + 2 * log_accesses
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // J.REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge(words, known, planned, self.side)
