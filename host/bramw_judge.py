#!/usr/bin/env python3
"""BRAM.12 to BRAM.14, the write side of block RAM: the judge of a run — docs/bram_plan.md, sections 39 and 40.

    bramw_judge.py <result.bin> <set>          judges a stored result as that set (bram_12_0, ...)

A run is stage 10: what the stage holds a run to — every record from its raw words, the streams, the gates, the log
of accesses walked against the list, the records in the schedule's order, each write the stream of its reading B with
the planned flip — is host/s4_judge.py's, unchanged, with the census read as block type 1. This file adds what the
step holds its run to.

  1. **The lists and the write block are the step's own**: made again here (host/bramw_states.py) from the design's
     record, the census and the table of BRAM.7, and compared word for word. So every bit a write may turn over is the
     table's place of a cell of `bram_b`.
  2. **The design, from the log alone.** What every reading of the design must be is worked out here from the content
     and the writes before it: the word of each cell through port A and through port B; the design's own check of
     every word of every memory against the content — how many differ, the signature, through both ports — and against
     another content. What the design says of its outputs, its counter and the die's number is set down and fails
     nothing, but that the counter goes on and that the clock was stopped where the run stops it.
  3. **The frames** of every state are the frames the stored runs of BRAM.6 (as loaded) or BRAM.8 (the content w19)
     read for their addresses, but for the bits of the cells that then stand turned over.
  4. **At each write**: both frames of the readings A, B and C are those stored frames but for the bits standing
     turned over, this write's among them in C. The bit at the place before is what the table and the content say.
  5. **The table**: for BRAM.12 a line a frame sent back — *as it was* if the three readings are alike and the stored
     frames. For BRAM.13 and BRAM.14 a line a cell — it *follows* if its two writes were whole, the bit at its place
     was as it must be before and after each, and the design read the cell as the content has it before the first
     and after the second, and the opposite between, through port A and, where port B shows the cell, through port B.
  6. **The run on the second frame** (BRAM.13, run 2): after its first write nothing is compared by the prober. Here
     every reading is held to what it is if the second frame of a stream is written, and to what it is if it is not;
     the answer is the one of the two that every reading fits, and a run that fits neither fails.
  7. The five registers, the words a write is held to, every status word and the edges of INIT: as S5.4
     (host/s5_4_judge.py).
  8. **Bit 5 of the status, held to what was said beforehand**: by the map of the check bits (host/check_word.py)
     asked of the stored frames with the bits that stand turned over. A run in which the bit is not as said is not
     failed for it: the chain does not go on.

No database is read and nothing is graded."""
from __future__ import annotations

import json
import struct
import sys
import zlib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bram_judge  # noqa: E402
import bramb_states as bs  # noqa: E402
import bramw_states as st  # noqa: E402
import check_word  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st4  # noqa: E402
import s4_judge as J  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402
from s4_judge import ERR_MASK, PCFG_DONE, REC, STAGE  # noqa: E402,F401
from s5_5_judge import alike, bits_between, named, with_bits  # noqa: E402,F401

FRAME = J.FRAME
LISTED = J.BITS_LISTED
LOG_ACCESSES = {(12, 0): 109, (12, 1): 181, (13, 0): 323, (13, 1): 341, (13, 2): 331, **{(14, k): 2238 for k in range(st.RUNS[14])}}   # with the stored table; a test holds them
# where the frames a run is held to were read: the stored runs of a step of the read side, and which of their states
BASES = {bs.LOADED_WITH: (ROOT / "evidence" / "bram_6_17A6", 6, 0), bs.CONFIRMS: (ROOT / "evidence" / "bram_8_17A6", 8, 0)}
WRITTEN, NOT_WRITTEN = "written", "not written"
# How far the design's counter may go on between two readings of it. The longest step of a list is the frames of a
# state and the three checks of every word after them. On the board the frames alone took 19,055,568 clocks for the
# 172 reads of a run of BRAM.6, and the stage's own bound, 1 << 24, is below that; a state of BRAM.6 with its fill and
# all its checks took 17,523,363 more. A pass over frames had the same in S4.4 (host/s4_4_judge.py), and the same bound.
COUNTER_STEP_MAX = 1 << 26


class Layout:
    """What the run script asks of the judge of a set: the form of a result, and the judging. A set is one run."""
    STAGE, REC, PCFG_DONE, ERR_MASK = STAGE, REC, PCFG_DONE, ERR_MASK

    def __init__(self, step: int, index: int) -> None:
        self.step, self.index, self.KIND, self.RUN = step, index, st.kind_of(step, index), (step, index)
        self.LOG_ACCESSES = LOG_ACCESSES[step, index]
        self.HDR = 64 + 16 + 2 * self.LOG_ACCESSES
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge_run(words, known, planned, self.step, self.index)


SETS = {name: Layout(step, index) for name, (step, index) in st.SETS.items()}


@lru_cache(maxsize=4)
def stored_base(content: str, directory: Path | None = None) -> dict:
    """Every frame the stored runs of the read side read with the memories holding `content`, each a passing run whose
    result is the board's: {"content", "frames": address -> words, "from": the names, "die": the number of the die their
    verdicts name, which must be one}."""
    if content not in BASES:
        raise ValueError(f"no stored runs read the frames with the memories holding {content!r}")
    root, step, state = BASES[content]
    root = root if directory is None else directory
    sets = {name for name, (s, _) in bs.SETS.items() if s == step}
    frames: dict[int, tuple] = {}
    names, dies = [], set()
    for d in sorted(root.glob("run[0-9][0-9]")):
        rec, raw = json.loads((d / "run.json").read_text()), (d / "result.bin").read_bytes()
        if rec.get("stage") not in sets or rec.get("verdict") != "PASS" or len(raw) % 4 or f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}" != rec.get("board_crc32"):
            raise ValueError(f"the stored run {named(d)} is no passing run of BRAM.{step}, or its result is not the board's")
        for far, frame in bram_judge.frames(list(struct.unpack("<%dI" % (len(raw) // 4), raw)))[state]["frames"].items():
            if frames.setdefault(far, tuple(frame)) != tuple(frame):
                raise ValueError(f"two stored reads have {far:#010x}, and not alike")
        names.append(named(d))
        dies.add((json.loads((d / "verdict.json").read_text()).get("pl") or {}).get("die"))
    if not frames:
        raise ValueError(f"no stored frame in {named(root)}")
    if len(dies) != 1 or not isinstance(min(dies, key=str), str):
        raise ValueError(f"the stored runs in {named(root)} do not name one die: {sorted(map(str, dies))}")
    return {"content": content, "frames": frames, "from": names, "die": dies.pop()}


def says_of_bit_5(check: check_word.Check, frames: dict, here: tuple, over: set) -> bool | None:
    """Whether a read that delivers the frames at `here` raises bit 5, where the places `over` — (address, word, bit) —
    stand turned over: True, False, or None where nothing can be said."""
    if any(f not in frames for f in here):
        return None
    return check.raises([with_bits(frames[f], [(w, b) for f_, w, b in over if f_ == f]) for f in here])


def turned(entry: tuple, next_of: dict, written: bool) -> tuple | None:
    """The place — (address, word, bit) — that a whole write of this entry of a write list turns over; None where it
    turns none. A bit in the second frame of its stream is turned over only if that frame is written."""
    far, flip = entry[:2]
    if flip == st4.FLIP_NONE:
        return None
    word, bit = flip >> 8, flip & 0xFF
    if word >= FRAME:
        return (next_of.get(far), word - FRAME, bit) if written else None
    return (far, word, bit)


def said_of_bit_5(todo: list[tuple], entries: list[tuple], next_of: dict, check: check_word.Check, frames: dict, written: bool) -> dict[int, bool | None]:
    """Of every record of a run that reads frames, by its number: whether bit 5 of the status shows after it — True,
    False, or None where nothing can be said — from the run's schedule and its write list alone: the stored frames,
    with the bits that then stand turned over, asked of the map of the check bits. Of the record of a write's
    transfer and of the status read after it nothing is said."""
    said_of: dict[int, bool | None] = {}
    i, over = 1, set()
    for item in todo:
        if item[0] == "reg":
            i += 1
        elif item[0] == "read":
            said_of[i] = says_of_bit_5(check, frames, tuple(range(item[1], item[1] + item[2])), over)
            i += 1
        elif item[0] == "write" and item[1] < len(entries):
            far = entries[item[1]][0]
            both = (far, next_of.get(far))                # the two frames of each reading of a write
            said_of[i] = said_of[i + 1] = says_of_bit_5(check, frames, both, over)      # readings A and B
            over ^= {turned(entries[item[1]], next_of, written)} - {None}
            said_of[i + 3] = says_of_bit_5(check, frames, both, over)                   # reading C
            i += st4.WRITE_RECORDS
    return said_of


def halves_in(maps: list[int]) -> list[int]:
    return [32 * x + b for x, m in enumerate(maps) for b in range(32) if m >> b & 1]


def step(c: dict, s: int, index: int) -> dict:
    """What run `index` of step `s` is held to beyond the stage."""
    out, known, par, log, recs, todo = c["out"], c["known"] or {}, c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, block, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["block"], c["writes"]
    bad = out["problems"].append
    second = s == 13 and index == st.SECOND

    # ---- 1. the lists and the block: the step's own, from the design's record, the census and the table of BRAM.7
    plan = None
    if not all(k in known for k in ("registers", "ram", "census", "table")):
        bad("the design's record, the census, or the table of BRAM.7 was not given: the run cannot be held to the step's plan")
    else:
        try:
            plan = st.plan_of(s, index, known, known["census"], known["table"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    if plan is not None and "replan" in c:                # BRAM.15: a step that makes these runs again holds its run to its own plan of them (host/bramp_judge.py)
        try:
            plan = c["replan"](plan)
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            plan = None
            bad(f"the plan of the step cannot be made again with the place of each memory: {type(e).__name__}: {e}")
    base = known.get("as_stored")
    if not isinstance(base, dict) or not base.get("frames") or base.get("content") != st.CONTENT[s]:
        base = None
        bad(f"the frames the read side stored with the memories holding {st.CONTENT[s]} were not given: no frame can be held to them")
    check = None
    try:
        check = check_word.Check(known["check_word"])
    except (ValueError, KeyError, TypeError):
        bad("the map of the check bits was not given: nothing can be said of bit 5")
    whole = False
    if plan is not None:
        if reads != plan["reads"]:
            bad("the list of reads is not the one the step has for this run")
        if entries != [(k_, a - PL_BASE if k_ != st.A_MARK else 0, v) for k_, a, v in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this run")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != plan["wblk"]:
            bad("the write block is not the one the step has for this run: its addresses, the bits of its cells and no other, the writes in the step's order")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        if par[J.P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))
    cells = plan["cells"] if plan else []
    next_of = {w["address"]: w["next"] for w in plan["write"]} if plan else {}

    # ---- 2. the design from its own side: every reading again from the log
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    answer = None
    cell_reads: dict[tuple[int, str], list[tuple]] = {}   # (cell, "A" or "B") -> every reading of it: (the write it follows, the bit)
    if plan is not None:
        made = [(k_, a, v, h) for (k_, a, v), h in zip(plan["entries"], plan["held"]) if k_ != st.A_MARK]
        if_written = [h for (k_, _, _), h in zip(plan["entries"], plan["held_if_the_second_frame_is_written"]) if k_ != st.A_MARK] if second else None
        got: list[tuple[int, dict, int]] = []             # (access, what the list holds it to, the value read)
        for at in range(1, min(len(log), len(made) + 1)):
            k_, a, _, h = made[at - 1]
            if (log[at][0] & ~3, bool(log[at][0] & 1)) != (a, k_ == st.A_WRITE):
                break                                     # the log is not the list from here on: the stage's judge has said so
            if h is not None:
                got.append((at, h, log[at][1]))
        if second:                                        # either answer is a result: the one that every reading fits
            fits = {NOT_WRITTEN: [at for at, h, v in got if h["wanted"] is not None and v != h["wanted"]],
                    WRITTEN: [at for at, h, v in got if if_written[at - 1]["wanted"] is not None and v != if_written[at - 1]["wanted"]]}
            told = [at for at, h, v in got if h["wanted"] != if_written[at - 1]["wanted"]]
            pl["the_second_frame"] = {"readings_that_tell": len(told), "readings_unlike_what_they_are_if_it_is_not_written": len(fits[NOT_WRITTEN]),
                                      "readings_unlike_what_they_are_if_it_is_written": len(fits[WRITTEN])}
            if not told:
                bad("the run did not come to a reading that tells whether the second frame of a stream is written")
            elif not fits[NOT_WRITTEN] or not fits[WRITTEN]:
                answer = NOT_WRITTEN if not fits[NOT_WRITTEN] else WRITTEN
            else:
                bad(f"the readings of the design fit neither answer: {len(fits[NOT_WRITTEN])} are unlike what they are if the second frame is not written "
                    f"(PL access {fits[NOT_WRITTEN][0]} the first), {len(fits[WRITTEN])} unlike what they are if it is (PL access {fits[WRITTEN][0]} the first)")
            if answer == WRITTEN:
                got = [(at, if_written[at - 1], v) for at, _, v in got]
        counter: list[int] = []
        stood = unlike = 0
        states_said, occasions, die = [], {}, {}
        for at, h, v in got:
            what, wanted = h["what"], h["wanted"]
            where = f"state {h['state']}" + (f", after write {h['after_write']}" if h["after_write"] is not None else "")
            if wanted is not None and v != wanted and not (second and answer is None and h["state"] > 0):
                unlike += 1
                bad(f"PL access {at} ({where}): {what} reads {v:#x}; by the content and the writes before, it is {wanted:#x}")
            if what == "the counter":
                if counter and v == counter[-1]:
                    stood += 1
                    bad(f"PL access {at}: the counter read {v:#010x} twice running: the design's clock did not go on")
                elif counter and (v - counter[-1]) % 2 ** 32 > COUNTER_STEP_MAX:
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {v:#010x}, more than {COUNTER_STEP_MAX} on: the design began again, or its clock is not the one it had")
                counter.append(v)
            elif what.startswith("the die's number"):
                die["low" if what.endswith("low") else "high"] = v
            elif what.startswith("the state"):
                states_said.append({"access": at, "state": h["state"], "after_write": h["after_write"], "when": h.get("when", "before a write, the clock stopped"),
                                    "reads": f"{v:#x}", "an_output_moved": bool(v & bs.MOVED), "the_clock_stopped": bool(v & bs.CLOCK_STOPPED)})
            elif what == "the events" or what.startswith("the halves whose port"):
                o = occasions.setdefault((h["state"], h["after_write"], h["when"]), {"events": None, "A": [], "B": []})
                if what == "the events":
                    o["events"] = v
                else:
                    o[h["port"]].append(v)
            elif "cell" in h:
                cell = cells[h["cell"]]
                bit, b = cell["bit_of_word"], cell["port_b"]
                data = known["ram"]["data_bits"]
                if what == "a word" and bit < data:
                    cell_reads.setdefault((h["cell"], "A"), []).append((h["after_write"], v >> bit & 1))
                elif what == "its parity bits" and bit >= data:
                    cell_reads.setdefault((h["cell"], "A"), []).append((h["after_write"], v >> (bit - data) & 1))
                elif b["shows"] and (what, b["register"]) in (("a word of port B", "DATA"), ("its parity bit", "PARITY")):
                    cell_reads.setdefault((h["cell"], "B"), []).append((h["after_write"], v >> b["bit"] & 1))
        moved = [{"state": k[0], "after_write": k[1], "when": k[2], "events": o["events"], "port_a": halves_in(o["A"]), "port_b": halves_in(o["B"])}
                 for k, o in occasions.items()]
        pl.update(readings=len(got), readings_held=sum(1 for _, h, _ in got if h["wanted"] is not None), readings_unlike=unlike, die=f"{die['high'] << 32 | die['low']:#017x}" if len(die) == 2 else None,
                  counter_readings=len(counter), counter_stood=stood, counter_first=f"{counter[0]:#010x}" if counter else None,
                  counter_last=f"{counter[-1]:#010x}" if counter else None,
                  counter_largest_step=max(((b_ - a_) % 2 ** 32 for a_, b_ in zip(counter, counter[1:])), default=None),
                  the_state=states_said[:4 * LISTED], an_output_moved_in=sum(1 for x in states_said if x["an_output_moved"]),
                  outputs=[dict(m, port_a=len(m["port_a"]), port_b=len(m["port_b"]), halves_port_a=m["port_a"][:LISTED], halves_port_b=m["port_b"][:LISTED]) for m in moved])
        if plan["clock_stopped_for_a_write"]:
            stops = [x for x in states_said if x["when"] == "before a write, the clock stopped"]
            pl["writes_with_the_clock_stopped"] = sum(1 for x in stops if x["the_clock_stopped"])
    out["pl"] = pl

    def turned_by(entry: int) -> tuple | None:
        """The place a whole write of this entry of the write list turns over; None where it turns none."""
        return turned(block["entries"][entry], next_of, answer == WRITTEN)

    # ---- 7. the five registers, and the words the run was given for three of them
    registers = J.registers_of(c["seen"], bad, whole)
    out["registers"] = registers
    under, in_s4_0 = known.get("registers_under_s2a"), known.get("cor1_in_s4_0")
    if not isinstance(under, dict) or any(not isinstance(under.get(name), str) for name in ("IDCODE", "CTL0", "STAT", "COR0")) or not isinstance(in_s4_0, str):
        bad("what the registers read in S3.0 and S4.0 was not given: the words a write is held to cannot be held to anything")
    else:
        held = {"IDCODE": under["IDCODE"], "CTL0": under["CTL0"], "COR1": in_s4_0}
        for name, p, mask in (("IDCODE", J.P_IDCODE, J.ID_MASK), ("CTL0", J.P_CTL0, 0xFFFFFFFF), ("COR1", J.P_COR1, 0xFFFFFFFF)):
            if par[p] != int(held[name], 16) & mask:
                bad(f"the {name} word the run was given is {par[p]:08x}; what was read before is {held[name]}")
            for value in registers[name]["values"]:
                if int(value, 16) != int(held[name], 16):
                    bad(f"{name} reads {value}; it read {held[name]} before")
        if int(in_s4_0, 16) >> 8 & 1 or any(int(value, 16) >> 8 & 1 for value in registers["COR1"]["values"]):
            bad("RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made (docs/s4_plan.md, section 5)")
        out["registers_held_to"] = held
        out["registers_beside_s2a"] = {name: {"under_s2a": under[name], "here": sorted(registers[name]["values"]),
                                              "alike": all(int(v, 16) == int(under[name], 16) for v in registers[name]["values"])} for name in ("STAT", "COR0")}

    # ---- 3. the frames of every state: as the read side stored them, but for the bits turned over
    standing_in: dict[int, set] = {}
    over: set = set()
    if plan is not None:
        for item in todo:
            if item[0] == "write" and item[1] < len(block["entries"]):
                over ^= {turned_by(item[1])} - {None}
            elif item[0] == "read" and item[4] == 0:
                standing_in[item[3]] = set(over)
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames: dict = {"states_read": len(by_state), "frames_a_state": sum(m for _, m in reads), "turned_over": [], "other_than_they_must_be": [], "bits_other": 0}
    if base is not None and plan is not None:
        frames["held_to"] = {"content": base["content"], "frames_stored": len(base["frames"]), "from": base["from"]}
        for k in sorted(by_state):
            if k not in standing_in:
                bad(f"state {k}: frames of it were read, and the schedule does not come to where it reads them"); continue
            if not second and k < len(plan["states"]):
                due = {(cells[n]["address"], cells[n]["word"], cells[n]["bit"]) for n in plan["states"][k]["turned_over"]}
                if standing_in[k] != due:
                    bad(f"state {k}: {len(standing_in[k])} cell(s) stand turned over when its frames are read; not those the step has for the state")
            for far, frame in sorted(by_state[k].items()):
                if far not in base["frames"]:
                    bad(f"state {k}: the read side did not store {far:#010x}"); continue
                want = [(w, b) for f, w, b in standing_in[k] if f == far]
                bits = bits_between(frame, base["frames"][far])
                for w, b in sorted(want):
                    frames["turned_over"].append({"state": k, "frame": f"{far:#010x}", "word": w, "bit": b, "reads_turned_over": (w, b) in bits})
                    if (w, b) not in bits:
                        bad(f"state {k}: the bit turned over ({far:#010x}, word {w}, bit {b}) reads as it was")
                other = [x for x in bits if x not in want]
                if other:
                    frames["bits_other"] += len(other)
                    if len(frames["other_than_they_must_be"]) < LISTED:
                        frames["other_than_they_must_be"].append({"state": k, "frame": f"{far:#010x}", "bits": len(other), "listed": [{"word": w, "bit": b} for w, b in other[:8]]})
                    bad(f"state {k}: the frame {far:#010x} differs in {len(other)} bit(s) from what the read side stored, and no write has left them turned over")
            if set(by_state[k]) != {far + j for far, m in reads for j in range(m)} and whole:
                bad(f"state {k}: the frames read are not those of the list")
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")

    # ---- 4. the writes: each the one the list has in its place; the two frames of its readings; the bit at the place
    by_entry: dict[int, dict] = {}
    over = set()
    readings_held = 0
    if plan is not None:
        if whole and (len(writes) != plan["writes"] or any(not w.get("whole") for w in writes)):
            bad(f"the run made {sum(1 for w in writes if w.get('whole'))} whole write(s); the step makes {plan['writes']}")
        for k, w in enumerate(writes):
            far, entry = int(w["address"], 16), w["entry"]
            by_entry[entry] = said = {"records": list(w["records"]), "whole": bool(w.get("whole")), "as_listed": False, "alike_and_as_stored": True}
            flip = st4.FLIP_NONE if w["flip"] is None else w["flip"]["word"] << 8 | w["flip"]["bit"]
            if entry >= len(plan["write_list"]) or (far, flip) != plan["write_list"][entry]:
                bad(f"write {entry} is at {w['address']} and turns over {w['flip']}; the step has no such write there"); continue
            said["as_listed"] = True
            n, back = plan["schedule"][entry]
            where = None if flip == st4.FLIP_NONE else (1, flip >> 8, flip & 0xFF) if flip >> 8 >= FRAME else (0, flip >> 8, flip & 0xFF)
            place = None if where is None else (next_of[far] if where[0] else far, where[1] % FRAME, where[2])
            for k_, name in zip(w["records"][:2] + w["records"][3:4], "ABC"):
                got_frames = recs[k_]["frames"]
                if recs[k_]["own"] != 0 or len(got_frames) != J.WS_FRAMES:
                    continue
                if place is not None:
                    said[name.lower()] = got_frames[where[0]][place[1]] >> place[2] & 1
                stand = over ^ ({turned_by(entry)} - {None}) if name == "C" else over
                for j, f in enumerate((far, next_of[far])):
                    if base is None or f not in base["frames"]:
                        said["alike_and_as_stored"] = False
                        continue
                    readings_held += 1
                    differ = bits_between(got_frames[j], with_bits(base["frames"][f], [(w_, b_) for f_, w_, b_ in stand if f_ == f]))
                    if differ:
                        said["alike_and_as_stored"] = False
                        bad(f"write {entry}: reading {name} (record {k_}) has {f:#010x} other than it must be in {len(differ)} bit(s), word {differ[0][0]} bit {differ[0][1]} the first: "
                            "what the read side stored of it, with the bits that stand turned over")
            if n is not None:
                out["writes"][k].update(cell=n, turns_it="back" if back else "over", bit_at_the_place_before=said.get("b"), bit_at_the_place_after=said.get("c"))
                due_bit = cells[n]["bit_before"] ^ int(place in over)
                if "b" in said and said["b"] != due_bit:
                    bad(f"write {entry}: the bit at the place reads {said['b']} before it; by the table, the content and the writes before, it is {due_bit}")
                if "c" in said and where[0] == 0 and said["c"] != 1 - due_bit:
                    bad(f"write {entry}: the bit at the place reads {said['c']} after it; it was to be turned over to {1 - due_bit}")
            if w.get("whole"):
                over ^= {turned_by(entry)} - {None}
    frames["frames_of_the_writes_readings_held"] = readings_held
    out["frames"] = frames

    # ---- 5. the run's table
    table: list[dict] = []
    follow = 0
    if plan is not None and s == 12:                      # a line a frame sent back as read
        same = base is not None and len(by_state) == 2 and by_state[0] == by_state[1] and not frames["bits_other"]
        for entry, (far, _) in enumerate(plan["write_list"]):
            e = by_entry.get(entry, {})
            row = {"frame": f"{far:#010x}", "the_frame_after": f"{next_of[far]:#010x}", "write": entry, "records": e.get("records", []),
                   "whole": bool(e.get("whole")), "the_three_readings_alike_and_as_stored": bool(e.get("whole") and e.get("alike_and_as_stored"))}
            row["as_it_was"] = bool(row["the_three_readings_alike_and_as_stored"] and e.get("as_listed") and same and not pl.get("readings_unlike"))
            table.append(row)
        follow = sum(1 for row in table if row["as_it_was"])
        if whole and follow != len(table):
            bad(f"{follow} of the run's {len(table)} frame(s) are as they were after being sent back as read")
    elif plan is not None:                                # a line a cell
        for n, cell in enumerate(cells):
            mine = [e for e, (n_, _) in enumerate(plan["schedule"]) if n_ == n]
            its = [by_entry.get(e, {}) for e in mine]
            holds, was = cell["loaded"], cell["bit_before"]
            row = {"half": cell["half"], "name": cell["name"], "index": cell["index"], "bit_of_word": cell["bit_of_word"], "parity": cell["parity"],
                   "address": f"{cell['address']:#010x}/{cell['word']}/{cell['bit']}", "inverted": cell["inverted"], "holds": holds, "writes": mine,
                   "bit": [{"write": e, "before": x.get("b"), "after": x.get("c")} for e, x in zip(mine, its)],
                   "port_b_shows_it": cell["port_b"]["shows"], "records": [x.get("records", []) for x in its], "the_design_read": {}}
            for port in "AB":
                seen_ = cell_reads.get((n, port), [])
                row["the_design_read"][port] = [alike([v for after, v in seen_ if after is None])] + [alike([v for after, v in seen_ if after == e]) for e in mine]
            if second:                                    # the question; again; the check; back
                taken = answer == WRITTEN
                bits = [1 - was if taken else was, was, 1 - was, was]
                row["the_second_frame_of_a_stream"] = answer
            else:
                bits = [1 - was, was]
            values = [holds] + [holds ^ int(b_ != was) for b_ in bits]
            row["follows"] = bool(all(x.get("whole") and x.get("as_listed") for x in its) and not (second and answer is None)
                                  and [x.get("c") for x in its] == bits and [x.get("b") for x in its] == [was] + bits[:-1]
                                  and [x["value"] for x in row["the_design_read"]["A"]] == values
                                  and (not cell["port_b"]["shows"] or [x["value"] for x in row["the_design_read"]["B"]] == values))
            table.append(row)
        follow = sum(1 for row in table if row["follows"])
        if whole and follow != len(table):
            first_not = next(row for row in table if not row["follows"])
            bad(f"{follow} of the run's {len(table)} cells follow; the first that does not is bit {first_not['bit_of_word']} of address {first_not['index']} of "
                f"{first_not['name']} ({first_not['address']})")
    out["table"] = table

    # ---- 7. the status words: an edge of INIT
    stood_before = c["status_words"][0][2] & J.INIT_EDGES
    edges = [(i, what, sts) for i, what, sts in c["status_words"] if sts & J.INIT_EDGES & ~stood_before]
    out["init_edges"] = [{"record": i, "where": what, "int_sts": f"{sts:08x}"} for i, what, sts in edges[:LISTED]]
    out["init_edges_before_the_run"] = f"{stood_before:#x}"
    if stood_before:
        bad(f"INT_STS before the run ({c['status_words'][0][2]:08x}) already records an edge of INIT (bits {stood_before:#x}): an edge after a write cannot be seen in it")
    if edges:
        bad(f"an edge of INIT is recorded in INT_STS ({edges[0][2]:08x}, {edges[0][1]}, record {edges[0][0]}) that was not there before the run")

    # ---- 8. bit 5, held to what could be said beforehand
    said_of: dict[int, bool | None] = {}
    if plan is not None and base is not None and check is not None:
        said_of = said_of_bit_5(todo, block["entries"], next_of, check, base["frames"], answer == WRITTEN)
    shown = out["bit_5"]["shown_after_records"]
    due_here = [i for i, says in sorted(said_of.items()) if says and i < len(recs)]
    nothing = [i for i, says in sorted(said_of.items()) if says is None and i < len(recs)]
    out["bit_5"].update(said_to_show_after_records=due_here, nothing_said_of_records=nothing, shown_where_nothing_was_said=sorted(set(shown) & set(nothing)),
                        shown_where_it_was_said_not_to=sorted(set(shown) - set(due_here) - set(nothing)), not_shown_where_it_was_said=sorted(set(due_here) - set(shown)))
    out["bit_5"]["as_said"] = bool(said_of) and not (out["bit_5"]["shown_where_it_was_said_not_to"] or out["bit_5"]["not_shown_where_it_was_said"]
                                                     or out["bit_5"]["still_set_after_clearing"] or out["bit_5"]["cleared_after_records"] != shown)
    by_read = {i: check.raises(recs[i]["frames"]) for i in said_of if i < len(recs) and recs[i]["own"] == 0 and recs[i]["frames"]} if check is not None else {}
    out["bit_5"]["by_the_frames_read"] = {"records": len(by_read), "not_as_they_say": [i for i, says in by_read.items() if says is not None and says != (i in shown)],
                                          "nothing_said_of": [i for i, says in by_read.items() if says is None]}

    out["run"] = {"step": f"BRAM.{s}", "kind": st.kind_of(s, index), "run": index, "content": st.CONTENT[s], "states": [x["name"] for x in plan["states"]] if plan else None,
                  "went_through": whole, "written": [{"address": f"{w['address']:#010x}", "address_after": f"{w['next']:#010x}"} for w in (plan["write"] if plan else [])],
                  "writes": plan["writes"] if plan else None, "lines": len(table), "lines_that_hold": follow, "bit_5_as_said": out["bit_5"]["as_said"],
                  "the_clock_stopped_for_a_write": bool(plan and plan["clock_stopped_for_a_write"]),
                  "what_it_cannot_show": "anything of a cell that was not turned over, but that the design's check of every word found it as the content has it; "
                                         "anything of a frame the run does not read; two bits of one frame changed at once"}
    if s != 12:
        out["run"].update(cells=len(table), cells_that_follow=follow, memories=list(dict.fromkeys(row["name"] for row in table)))
    if second:
        out["run"]["the_second_frame_of_a_stream"] = answer
    if plan is not None and plan["clock_stopped_for_a_write"] and whole and pl.get("writes_with_the_clock_stopped") != plan["writes"]:
        bad(f"the clock of the memories read as stopped before {pl.get('writes_with_the_clock_stopped')} of the run's {plan['writes']} writes")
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


def judge_run(words: list[int], known: dict | None, planned: list[int], s: int, index: int) -> dict:
    if isinstance(known, dict) and isinstance(known.get("census"), dict):       # the reads are of block type 1, and the stage's judge holds the list to that
        known = dict(known, census=dict(known["census"], block_type_read=st.BLOCK_TYPE))
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: step(c, s, index))


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[2] not in SETS:
        print(__doc__); return 2
    import s1a_run
    try:
        words = J.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = SETS[argv[2]].judge(words, s1a_run.known_for(argv[2]), s1a_run.planned_words(s1a_run.set_of(argv[2])))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
