#!/usr/bin/env python3
"""BRAM.16s, the second experiment of 2026-12-27 (README.md here): what its one run is given, and how its result is read.

Not a program of the plan: it has no tests of the suite and no mutants, and nothing under host/ is changed for it. It
calls the programs of BRAM.15 as they are and makes two things of its own — the lists of the run, and what is said of
its result beyond what the stage's judge holds.

**The run.** The bit that halted the search — the first bit of the gap of the search's frame — sent other than it
reads by itself: no cell is turned over, and no other bit of the gap goes out other than it reads. Two writes of the
same frame:

    write 0    the bit sent other than it reads (it reads zero: sent as one)
    write 1    the bit sent other than it reads again (if it then reads one: sent as zero)

In both the frame after goes out as reading B has it; its bit at the same place is named, so that reading C sets
down what it reads and does not hold it — on 2026-12-27 it read one after a write that had sent it as zero.

Three states — before, after write 0, after write 1 — and in each the same frames are read: four of the six columns
of block type 1 that hold cells, whole: the column written, the same column of the other half of the device, and the
two other columns of the half written. In each state the design checks every word of every memory through both of
its ports.

**How it is read.** By the stage's judge (host/s4_judge.py) — the lists, the block, every stream held to what a
write may be, readings A, B and C, the registers, the status — and, of the experiment, by `rest` below: the run is
held to the plan made here; the frames before the writes are held to the stored ones; and what the bit reads after
each write, which frames read other than stored in each state, and what the design read, are set down as the run's
answer and fail nothing."""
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

NAME = "bram_16s"
STAGE = st.set_name(st.SEARCH, 0)                         # bram_16_0: the set whose place in the run script's table the experiment's takes
FRAME = J.FRAME
N_WRITES = 2
STATES = ("before", "the bit sent other than it reads", "the bit sent other than it reads again")
KIND = "BRAM.16s, an experiment: the first bit of the gap of the search's frame sent other than it reads by a write, and again by a second; no cell turned over"
LISTED = 16
# said beforehand, each of them a guess: what the bit reads at reading C of each write — in the frame written, in the frame after —
# in how many frames of the column written it reads one in the state after write 0, and in how many frames it reads one after write 1
def said_beforehand(frames_of_the_column: int) -> dict:
    return {"at_reading_c": [[1, 1], [0, 0]], "frames_of_the_column_written_with_the_bit_as_one": [0, frames_of_the_column, 0], "frames_elsewhere_with_any_bit_other": [0, 0, 0],
            "bits_other_than_the_bit_s_place": [0, 0, 0], "the_design_reads_the_content_in_every_state": True}


def columns(far: int, design: dict, census: dict, table) -> list[int]:
    """A frame of each column the run reads whole: the column written, the same column of the other half of the device
    (bit 22 of the address), and the other columns with cells of the half written."""
    cols = w.columns_with_cells(design, census, table)
    mine = next(c for c in cols if far in c)
    twin = next((c for c in cols if far ^ 1 << 22 in c), None)
    if twin is None:
        raise ValueError(f"the address {far:#010x} has no column with cells at the other value of its bit 22")
    beside = [c for c in cols if c is not mine and c is not twin and (c[0] ^ far) >> 22 & 1 == 0]
    return [mine[0], twin[0]] + [c[0] for c in beside]


def accesses(design: dict, cells: list[dict]) -> tuple[list[tuple[int, int, int]], list[dict | None], list[dict]]:
    """The list of accesses — (kind, address, value) an entry, the marks with address 0; for every entry that is no
    mark what is known of its reading beforehand ({"state", "after_write", "what", "wanted", "compared", ...}, `wanted`
    with every memory holding the content, None where nothing is known); and the states. As host/bramp_states.py and
    host/bramw_states.py build theirs: a write at the beginning of each state after the first; after it the state,
    the record, a word of each of the two memories of the frame's gap through both ports, and the count of words
    unlike the content; then the checks of every word, the frames, and the checks again. Before the first write
    every reading that depends on what a memory holds is compared by the prober; after it none is."""
    reg, do, show, record = st9.registers(design), design["do"], design["show"], design["record"]
    ram, f = design["ram"], bs.facts(design)
    name = st.CONTENT[st.SEARCH]
    k, other = bs.number_of(design, name), bs.control_of(design, name)
    hold = w.Hold(design, name)
    out: list[tuple[int, int, int]] = []
    held: list[dict | None] = []
    at = {"state": 0, "write": None}

    def write(name_: str, value: int) -> None:
        out.append((A_WRITE, reg[name_], value)); held.append(None)

    def command(action: str | None, shows: str, low: int = 0) -> None:
        write("COMMAND", (do[action] << 8 if action else 0) | show[shows] << 12 | low)

    def read(name_: str, what: str, wanted, **more) -> None:
        compared = more.pop("compared", True) and wanted is not None and at["state"] == 0
        out.append((A_EXPECT, reg[name_], wanted) if compared else (A_READ, reg[name_], 0))
        held.append(dict({"state": at["state"], "after_write": at["write"], "what": what, "wanted": wanted, "compared": compared}, **more))

    def the_record(when: str) -> None:
        command(None, "record", record["events"]); read("OTHER", "the events", None, when=when)
        for port, places in (("A", record["moved_a"]), ("B", record["moved_b"])):
            for x, place in enumerate(places):
                command(None, "record", place); read("OTHER", f"the halves whose port {port} moved", None, port=port, first=32 * x, when=when)

    def the_word(c: dict, n: int, when: str) -> None:
        v = hold.word(c["half"], c["index"])
        write("WORD", c["half"] << 16 | c["index"])
        read("DATA", "a word", v & ((1 << ram["data_bits"]) - 1), cell=n, when=when)
        read("PARITY", "its parity bits", v >> ram["data_bits"], cell=n, when=when)
        t = c["port_b"]["t"]
        vb = bs.word_b(v, t, f[7][c["half"]], ram["data_bits"])
        write("WORD", 1 << 31 | c["half"] << 16 | t << 12 | c["index"])
        read("DATA", "a word of port B", vb & 0xFF, cell=n, when=when)
        read("PARITY", "its parity bit", vb >> 8, cell=n, when=when)

    def whole(when: str) -> None:
        said = hold.whole(other)
        command("check", "differed", k)
        read("SIGNATURE", "the signature", said["signature"], when=when)
        read("OTHER", "the words that differ from the content", hold.unlike(), when=when)
        command("check_b", "differed", k)
        read("SIGNATURE", "the signature through port B", said["signature_b"], when=when)
        read("OTHER", "the words of port B that differ from the content", said["unlike_b"], when=when)
        command("check", "differed", bs.number_of(design, other))
        read("OTHER", f"the words that differ from {other}", said["control"], when=when, control=other)
        read("COUNT", "the counter", None, when=when)

    def state(s: int, entry: int | None) -> None:
        at.update(state=s, write=None)
        if entry is not None:
            command("forget", "state")
            out.append(s41.mark_write(entry)); held.append(None)
            at["write"] = entry
            command(None, "state"); read("OTHER", "the state", None, when="after a write")
            the_record("after a write")
            for n, c in enumerate(cells):
                the_word(c, n, "after a write")
            command("check", "differed", k)
            read("OTHER", "the words that differ from the content", hold.unlike(), when="after a write")
            read("COUNT", "the counter", None, when="after a write")
        else:
            for n, c in enumerate(cells):
                the_word(c, n, "before the frames")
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
    state(0, None)
    for entry in range(N_WRITES):
        state(1 + entry, entry)
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out, held, [{"name": STATES[s], "writes": int(s > 0)} for s in range(len(STATES))]


def plan(design: dict, census: dict, table, frames: dict) -> dict:
    """Everything the run is given and held to."""
    low, s = st.cell_of_search(0, design, census, table)             # the search's frame and its gap, by the search's own rule
    high, s_high = st.cell_of_search(1, design, census, table)
    far = low["address"]
    if high["address"] != far or s["gap"] != s_high["gap"]:
        raise ValueError("the search's two cells do not lie on the two sides of one gap of one frame")
    lay = s2_2_shares.layout(census)
    after = s2_2_shares.register_after(lay, far, 0)
    if after != far + 1 or lay["column"].get(after) != lay["column"][far]:
        raise ValueError(f"the address after {far:#010x} is not the next frame of its column")
    if far not in frames or after not in frames:
        raise ValueError(f"the read side did not store {far:#010x} and the frame after it")
    bits = st.gap_bits(s, frames[far])
    bit = bits[0]                                                    # the first bit of the gap: the one the search's first write sent other
    if bit["reads"] != 0 or frames[after][bit["word"]] >> bit["bit"] & 1:
        raise ValueError("the first bit of the gap does not read zero in the stored frame and in the frame after it")
    here, there = s4_block2.bit_of(bit["word"], bit["bit"]), s4_block2.bit_of(FRAME + bit["word"], bit["bit"])
    other = [(far, bit["word"], 1 << bit["bit"])]                    # the one bit a write of this run may send other than it reads
    named = [(far, FRAME + bit["word"], 1 << bit["bit"])]            # the same place of the frame after: sent as read, set down at reading C, not held
    with_names = [(far, s41.FLIP_NONE, (here, there))] * N_WRITES
    block = s4_block3.write_block([far], [], named, other, with_names)
    cells = [dict(low), dict(high)]
    acc, held, states = accesses(design, cells)
    if s41.n_writes(acc) != N_WRITES:
        raise ValueError(f"the list of accesses has {s41.n_writes(acc)} writes; the run makes {N_WRITES}")
    cols = columns(far, design, census, table)
    rd = w.reads_of(13, 0, design, census, table, cols)              # each of those columns whole, in the census's order
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    log = st9.planned_log(acc, design)
    n = s41.result_words(len(states), len(rd), len(log), N_WRITES)
    if n > s41.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {n} words; its area holds {s41.RESULT_MAX_WORDS}")
    return {"kind": KIND, "content": st.CONTENT[st.SEARCH], "cells": cells, "stretch": s, "gap": bits, "the_bit": bit, "columns": cols,
            "frames_of_the_column_written": len(next(col for col in w.columns_with_cells(design, census, table) if far in col)),
            "states": states, "reads": rd, "entries": acc, "held": held, "log": log,
            "may_write": st9.may_write(acc, design) | s4_block3.PL_WRITE_OTHER, "acc": st9.acc_words(acc, design), "writes": N_WRITES,
            "write_list": [(far, s41.FLIP_NONE)] * N_WRITES, "names": [names for _, _, names in with_names], "wblk": block, "places": [], "named": named,
            "sent_other": other, "write": [{"address": far, "next": after}], "hdr": 64 + s41.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * s41.REGS + len(states) * len(rd) + s41.WRITE_RECORDS * N_WRITES, "result_words": n}


def spans(fars: list[int]) -> list[str]:
    """Addresses as runs of consecutive ones."""
    out, fars = [], sorted(fars)
    for k, far in enumerate(fars):
        if k and far == fars[k - 1] + 1:
            out[-1][1] = far
        else:
            out.append([far, far])
    return [f"{a:#010x}" if a == b else f"{a:#010x}..{b:#010x} ({b - a + 1})" for a, b in out]


def rest(c: dict) -> dict:
    """What the run is held to beyond the stage, and the experiment's answer."""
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
            p = plan(known, known["census"], known["table"], base["frames"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            bad(f"the plan of the experiment cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if p is not None:
        if reads != p["reads"]:
            bad("the list of reads is not the one the experiment has")
        if entries != [(k_, a - PL_BASE if k_ != A_MARK else 0, v) for k_, a, v in p["entries"]]:
            bad("the list of accesses is not the one the experiment has")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != p["wblk"]:
            bad("the write block is not the one the experiment has: its address, no cell, the first bit of the gap and the same place of the frame after, two writes")
        if par[19] != p["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the experiment has {p['may_write']:#010x}")
        if par[J.P_WRITES] != p["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the experiment makes {p['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(p["states"]) and len(log) == len(p["log"])
                 and len(recs) == p["records"] and all(r["code"] == 0 for r in recs))
    far = p["write"][0]["address"] if p else None
    after = p["write"][0]["next"] if p else None
    bit = p["the_bit"] if p else None

    # ---- the writes, from the frames: what the bit read before, was sent as, and reads after — in the frame written and in the frame after
    rows: list[dict] = []
    last_c = [list(base["frames"][f]) if base is not None and f in base["frames"] else None for f in (far, after)] if p else [None, None]
    if p is not None:
        if whole and (len(writes) != p["writes"] or any(not w_.get("whole") for w_ in writes)):
            bad(f"the run made {sum(1 for w_ in writes if w_.get('whole'))} whole write(s); the experiment makes {p['writes']}")
        for w_ in writes:
            entry = w_["entry"]
            if entry >= N_WRITES or int(w_["address"], 16) != far or w_["flip"] is not None:
                bad(f"write {entry} is at {w_['address']} and turns over {w_['flip']}; the experiment has no such write"); continue
            row = {"write": entry, "state": w_["state"], "records": list(w_["records"]), "whole": bool(w_.get("whole")), "the_stream_is_what_a_write_may_be": w_.get("stream_is_the_plan_s")}
            got = {}
            for k_, name in zip(w_["records"][:2] + w_["records"][3:4], "ABC"):
                if recs[k_]["own"] == 0 and len(recs[k_]["frames"]) == J.WS_FRAMES:
                    got[name] = recs[k_]["frames"]
            if "A" in got:
                for j, f in enumerate((far, after)):
                    if last_c[j] is None:
                        continue
                    differ = bits_between(got["A"][j], last_c[j])
                    if differ:
                        bad(f"write {entry}: reading A (record {w_['records'][0]}) has {f:#010x} other than "
                            + ("the read side stored it" if not rows else "reading C of the write before left it")
                            + f" in {len(differ)} bit(s), word {differ[0][0]} bit {differ[0][1]} the first")
            if "B" in got and len(w_["records"]) > 2:
                sent = recs[w_["records"][2]].get("stream")
                at_ = lambda frame: frame[bit["word"]] >> bit["bit"] & 1     # noqa: E731
                row["the_bit"] = {"read_before": at_(got["B"][0]), "of_the_frame_after_read_before": at_(got["B"][1])}
                if sent:
                    data = sent[J.WS_DATA:J.WS_DATA + J.WS_FRAMES * FRAME]
                    row["the_bit"].update(sent=at_(data[:FRAME]), of_the_frame_after_sent=at_(data[FRAME:]))
                if "C" in got:
                    row["the_bit"].update(read_after=at_(got["C"][0]), of_the_frame_after_read_after=at_(got["C"][1]))
                    row["reading_c_other_than_reading_b"] = [{"frame": "the one written" if j == 0 else "the one after it", "word": wd, "bit": b_}
                                                             for j in (0, 1) for wd, b_ in bits_between(got["C"][j], got["B"][j])][:LISTED]
                    last_c = [list(got["C"][0]), list(got["C"][1])]
            rows.append(row)

    # ---- the design from its own side: every reading held to the content; a reading that is otherwise after a write is set down, and fails nothing
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    unlike: list[dict] = []
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    if p is not None:
        made = [(k_, a, v, h) for (k_, a, v), h in zip(p["entries"], p["held"]) if k_ != A_MARK]
        counter: list[int] = []
        held_n = stood = moved = 0
        die: dict = {}
        for at in range(1, min(len(log), len(made) + 1)):
            k_, a, _, h = made[at - 1]
            if (log[at][0] & ~3, bool(log[at][0] & 1)) != (a, k_ == A_WRITE):
                break                                     # the log is not the list from here on: the stage's judge has said so
            if h is None:
                continue
            v, what = log[at][1], h["what"]
            if h["wanted"] is not None:
                held_n += 1
                if v != h["wanted"]:
                    unlike.append({"access": at, "state": h["state"], "after_write": h["after_write"], "what": what, "when": h.get("when"), "reads": f"{v:#x}", "with_the_content": f"{h['wanted']:#x}"})
                    if h["state"] == 0:
                        bad(f"PL access {at} (state 0, before any write): {what} reads {v:#x}; with the content it is {h['wanted']:#x}")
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
        pl.update(readings_held_to_the_content=held_n, readings_unlike_the_content=len(unlike), die=f"{die['high'] << 32 | die['low']:#017x}" if len(die) == 2 else None,
                  counter_readings=len(counter), counter_stood=stood, an_output_moved_in=moved)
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

    # ---- the frames of the three states: before the writes they are the stored ones; after a write, where they are otherwise is the answer
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    said_of: list[dict] = []
    column: set = set()
    if base is not None and p is not None:
        column = set(next(col for col in w.columns_with_cells(known, known["census"], known["table"]) if far in col))
        for k in sorted(by_state):
            places: dict[tuple[int, int], list[int]] = {}
            for f, frame in sorted(by_state[k].items()):
                if f not in base["frames"]:
                    bad(f"state {k}: the read side did not store {f:#010x}"); continue
                for x in bits_between(frame, base["frames"][f]):
                    places.setdefault(x, []).append(f)
            if k == 0 and places:
                n_ = sum(len(v) for v in places.values())
                bad(f"state 0: before any write {n_} bit(s) read other than the read side stored them, word {min(places)[0]} bit {min(places)[1]} of {min(places[min(places)]):#010x} the first")
            mine = places.get((bit["word"], bit["bit"]), [])
            said_of.append({"state": k, "frames_read": len(by_state[k]), "bits_other_than_stored": sum(len(v) for v in places.values()),
                            "the_bit_reads_other_in": {"frames": len(mine), "of_the_column_written": sum(1 for f in mine if f in column), "which": spans(mine)[:LISTED]},
                            "other_places": [{"word": wd, "bit": b_, "frames": len(v), "which": spans(v)[:LISTED]} for (wd, b_), v in sorted(places.items())
                                             if (wd, b_) != (bit["word"], bit["bit"])][:LISTED],
                            "bits_at_other_places": sum(len(v) for x, v in places.items() if x != (bit["word"], bit["bit"])),
                            "frames_outside_the_column_written_with_any_bit_other": len({f for v in places.values() for f in v if f not in column})})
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

    # ---- the answer
    by = {row["write"]: row.get("the_bit", {}) for row in rows}
    of = {x["state"]: x for x in said_of}
    answer = {"at_reading_c": [[by.get(k, {}).get("read_after"), by.get(k, {}).get("of_the_frame_after_read_after")] for k in range(N_WRITES)],
              "frames_of_the_column_written_with_the_bit_as_one": [of[k]["the_bit_reads_other_in"]["of_the_column_written"] if k in of else None for k in range(len(STATES))],
              "frames_elsewhere_with_any_bit_other": [of[k]["frames_outside_the_column_written_with_any_bit_other"] if k in of else None for k in range(len(STATES))],
              "bits_other_than_the_bit_s_place": [of[k]["bits_at_other_places"] if k in of else None for k in range(len(STATES))],
              "the_design_reads_the_content_in_every_state": None if p is None or not whole else not unlike}
    out["table"] = rows
    out["experiment"] = dict(answer, name="BRAM.16s", the_bit=None if bit is None else {"address": f"{far:#010x}", "word": bit["word"], "bit": bit["bit"]},
                             writes_with_their_readings=sum(1 for row in rows if "read_after" in row.get("the_bit", {})), writes_planned=N_WRITES,
                             the_design_s_readings_unlike_the_content=unlike[:64], said_beforehand=said_beforehand(len(column)), as_said=answer == said_beforehand(len(column)),
                             the_bit_reads_as_stored_at_the_end=None if len(STATES) - 1 not in of else of[len(STATES) - 1]["bits_other_than_stored"] == 0)
    out["run"] = {"step": "BRAM.16s", "kind": KIND, "experiment": True, "content": st.CONTENT[st.SEARCH], "states": list(STATES), "went_through": whole,
                  "written": [{"address": f"{far:#010x}", "address_after": f"{after:#010x}"}] if p else [], "writes": N_WRITES, "columns_read": [f"{x:#010x}" for x in p["columns"]] if p else None,
                  "what_it_cannot_show": "what the bit is; anything of a frame the run does not read — two of the six columns with cells, and every frame of another block type; "
                                         "whether the second frame of a stream is written; anything of a cell turned over while the bit stands other than it read"}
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


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    if isinstance(known, dict) and isinstance(known.get("census"), dict):       # as host/bramp_judge.py's judge_run has it: the reads are of block type 1
        known = dict(known, census=dict(known["census"], block_type_read=st.BLOCK_TYPE))
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=rest)


class Layout(bramp_judge.Layout):
    """What the run script asks of the judge of a set: the form of a result, and the judging."""

    def __init__(self, log_accesses: int) -> None:
        super().__init__(st.SEARCH, 0)
        self.KIND = KIND
        self.LOG_ACCESSES = log_accesses
        self.HDR = 64 + 16 + 2 * log_accesses
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // J.REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge(words, known, planned)
