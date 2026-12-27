#!/usr/bin/env python3
"""BRAM.16h, the experiment of 2026-12-27 (README.md here): what its one run is given, and how its result is read.

Not a program of the plan: it has no tests of the suite and no mutants, and nothing under host/ is changed for it. It
calls the programs of BRAM.15 as they are (host/bramp_states.py, host/bramp_judge.py, host/s4_block3.py) and makes
one thing of its own — the list of writes.

**The run.** The search's run of the high side (bram_16_1) with another write list: the same cell (the search's own
rule, host/bramp_states.py, cell_of_search), the same frame, the same list of reads, the same list of accesses but for
how many writes it has. Four writes, each turning the cell over from what reading B has, the cell named so that
reading C sets it down:

    writes 0 and 1    every bit of the gap as it reads
    writes 2 and 3    the one bit of the gap that reads one in the stored frame sent other than it reads; every other
                      bit of the gap as it reads

The block names, to be sent other than it reads, that one bit and no other: no other bit of the gap can go out other
than reading B has it. Both things have been sent to this device before — a frame with the gap as read seven times
(BRAM.12, BRAM.13), that bit as zero six times (BRAM.13m) — to cells of memories on the low side.

**How it is read.** By the search's judge (host/bramp_judge.py, `search`), over the plan made here in the place of
the search's: every hold of the stage and of the search stands — the lists, the block, the streams, readings A and C
of each write, the design's readings after each write held to the frames, the frames of the two states, the
registers, the status words. One line of that judge is taken out, by its exact words, where the run is whole: that
fewer writes were made than the gap has bits, which is so by what this run is. What the search's judge says of a
"place" is not the experiment's answer and is set aside under a name of its own; the experiment's answer is which of
the four writes were kept."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramp_judge  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_states as w  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as s41  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
import s4_judge as J  # noqa: E402

NAME = "bram_16h"
SIDE = 1                                                  # the high side: the search's run 1
STAGE = st.set_name(st.SEARCH, SIDE)                      # bram_16_1: the set whose place in the run script's table the experiment's takes
AS_READ, SENT_OTHER = (0, 1), (2, 3)                      # the writes with the gap as read; those with the bit that reads one sent other
N_WRITES = len(AS_READ) + len(SENT_OTHER)
KIND = "BRAM.16h, an experiment: a cell of the memory on the high side turned over by four writes, two with the gap as read and two with its bit that reads one sent other"
SAID_BEFOREHAND = {"kept_with_the_gap_as_read": [False, False], "kept_with_the_bit_sent_other": [True, True], "the_cell_stands_turned_over_at_the_end": False,
                   "bits_of_the_gap_that_read_other_after_a_write": [], "the_frame_after_as_before_at_every_write": True}


def plan(index: int, design: dict, census: dict, table, frames: dict) -> dict:
    """Everything the run is given and held to: host/bramp_states.py's plan_of_search with the experiment's write list
    in the place of the search's, and a block that lets one bit of the gap be sent other than it reads."""
    if index != SIDE:
        raise ValueError("the experiment is of the memory on the high side, and of no other")
    cell, s = st.cell_of_search(index, design, census, table)
    if s["side"] != st.SIDES[SIDE]:
        raise ValueError(f"the cell the search's rule gives lies on the {s['side']} side")
    far = cell["address"]
    if far not in frames:
        raise ValueError(f"the read side did not store {far:#010x}: what the bits of the gap read is not known")
    lay = s2_2_shares.layout(census)
    after = s2_2_shares.register_after(lay, far, 0)
    if after != far + 1 or lay["column"].get(after) != lay["column"][far]:
        raise ValueError(f"the address after {far:#010x} is not the next frame of its column")
    bits = st.gap_bits(s, frames[far])
    ones = [b for b in bits if b["reads"] == 1]
    if len(ones) != 1:
        raise ValueError(f"{len(ones)} bits of the gap read one in the stored frame; the experiment is of a gap in which one does")
    one = ones[0]
    todo = [{"write": k, "number": one["number"], "word": one["word"], "bit": one["bit"], "last": False, "sent_other": k in SENT_OTHER} for k in range(N_WRITES)]
    turned, place = s4_block2.bit_of(cell["word"], cell["bit"]), s4_block2.bit_of(one["word"], one["bit"])
    flips = [(far, cell["word"], 1 << cell["bit"])]
    named = [(far, cell["word"], 1 << cell["bit"])]
    other = [(far, one["word"], 1 << one["bit"])]            # the one bit a write of this run may send other than it reads
    with_names = [(far, turned, (turned, place) if t["sent_other"] else (turned,)) for t in todo]
    block = s4_block3.write_block([far], flips, named, other, with_names)
    acc, held, states = st.search_accesses(design, cell, len(todo))
    if s41.n_writes(acc) != len(todo):
        raise ValueError(f"the list of accesses has {s41.n_writes(acc)} writes and the write list {len(todo)}")
    rd = w.reads_of(13, 0, design, census, table, [far])     # the column written, whole — as the search reads it
    if len(rd) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(rd)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    log = st9.planned_log(acc, design)
    n = s41.result_words(len(states), len(rd), len(log), len(todo))
    if n > s41.RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {n} words; its area holds {s41.RESULT_MAX_WORDS}")
    return {"kind": KIND, "step": st.SEARCH, "run": index, "side": st.SIDES[index], "content": st.CONTENT[st.SEARCH], "cells": [cell], "stretch": s, "gap": bits, "search": todo,
            "the_bit_that_reads_one": one, "states": states, "reads": rd, "entries": acc, "held": held, "log": log,
            "may_write": st9.may_write(acc, design) | s4_block3.PL_WRITE_OTHER, "acc": st9.acc_words(acc, design), "writes": len(todo),
            "write_list": [(far, turned)] * len(todo), "names": [names for _, _, names in with_names], "wblk": block, "places": flips, "named": named,
            "sent_other": other, "write": [{"address": far, "next": after}], "hdr": 64 + s41.FIXED_BLOCK + 2 * len(log),
            "records": 2 + 2 * s41.REGS + len(states) * len(rd) + s41.WRITE_RECORDS * len(todo), "result_words": n}


def rest(c: dict) -> dict:
    """The search's judge over the experiment's plan, and the experiment's answer beside it."""
    was = st.plan_of_search
    st.plan_of_search = plan                              # for this one call: the judge makes its plan by host/bramp_states.py's plan_of
    try:
        out = bramp_judge.search(c, SIDE)
    finally:
        st.plan_of_search = was
    as_the_search_has_it = out.pop("search", {})
    rows = out.get("table") or []
    taken_out = []
    line = f"{as_the_search_has_it.get('writes_that_asked_a_bit')} of the {as_the_search_has_it.get('bits_of_the_gap')} bits of the gap have their write's readings"
    if as_the_search_has_it.get("writes_that_asked_a_bit") == N_WRITES and out["problems"].count(line) == 1:
        out["problems"].remove(line)                      # so by what this run is: four writes, where the search has one for each bit of the gap
        taken_out.append(line)
    for row in rows:
        other = row["write"] in SENT_OTHER
        row["the_bit_was_sent"] = "other than it reads" if other else "as it reads"
        if not other and "the_bit" in row:                # the search's judge has every write send its bit other; these two send it as read
            b = row["the_bit"]
            row["the_bit"] = {"read_before": b["read_before"], "sent": b["read_before"], "read_after": b["read_after"], "reads_as_sent": b["read_after"] == b["read_before"]}
    by = {row["write"]: row for row in rows}
    kept = lambda ks: [by[k].get("kept") if k in by else None for k in ks]   # noqa: E731
    found = {"kept_with_the_gap_as_read": kept(AS_READ), "kept_with_the_bit_sent_other": kept(SENT_OTHER),
             "the_cell_stands_turned_over_at_the_end": as_the_search_has_it.get("the_cell_stands_turned_over_at_the_end"),
             "bits_of_the_gap_that_read_other_after_a_write": as_the_search_has_it.get("bits_of_the_gap_that_read_other_after_a_write"),
             "the_frame_after_as_before_at_every_write": bool(rows) and all(row.get("the_frame_after_as_before") for row in rows)}
    out["experiment"] = dict(found, name="BRAM.16h", side=st.SIDES[SIDE], writes_with_their_readings=sum(1 for row in rows if "kept" in row), writes_planned=N_WRITES,
                             every_reading_of_the_design_agrees=as_the_search_has_it.get("every_reading_of_the_design_agrees"),
                             said_beforehand=SAID_BEFOREHAND, as_said=found == SAID_BEFOREHAND,
                             taken_out_of_the_search_s_judge=taken_out,
                             what_the_search_s_judge_says_and_is_not_the_experiment_s=as_the_search_has_it)
    if "run" in out:
        out["run"].update(step="BRAM.16h", kind=KIND, experiment=True,
                          what_it_cannot_show="what any bit of the gap is; anything of a bit of the gap other than the one that reads one, none of which is sent other than "
                                              "it reads; anything of a memory other than the cell's; why a write was kept or was not; anything of a frame the run does not read")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    if isinstance(known, dict) and isinstance(known.get("census"), dict):       # as host/bramp_judge.py's judge_run has it: the reads are of block type 1
        known = dict(known, census=dict(known["census"], block_type_read=st.BLOCK_TYPE))
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=rest)


class Layout(bramp_judge.Layout):
    """What the run script asks of the judge of a set: the search's, with the experiment's count of accesses and judge."""

    def __init__(self, log_accesses: int) -> None:
        super().__init__(st.SEARCH, SIDE)
        self.KIND = KIND
        self.LOG_ACCESSES = log_accesses
        self.HDR = 64 + 16 + 2 * log_accesses
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // J.REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge(words, known, planned)
