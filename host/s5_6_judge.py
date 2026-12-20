#!/usr/bin/env python3
"""Judge a result of a run of S5.6 on the host — docs/s5_plan.md, sections 21 and 22.

    s5_6_judge.py <result.bin> <set>     judge the result of that set (s5_6_p0 .. s5_6_p5, s5_6r0 .. s5_6r23)

The run is one of stage 10, and everything the stage's judge holds of a result it holds of this one (host/s4_judge.py,
`judge`, used here and not changed): the sizes, the parameters echoed, the gates, every record from its raw words, the
log walked against the list, every write — the stream made again from reading B and the write list, A against B, C
against what was sent, STAT — and what all that implies for the header.

Then the step, which is this file. **It is not given what hangs on what in the design, and a verdict says nothing of
it**: a run passes when the design read what can be said of any nets, every turn was read, and nothing else moved in
the frames. What the outputs read where it cannot be said is set down in the verdict as it was read, for the program
that reads the graph (host/s5_6_find.py).

  1. **The lists and the block are the step's own** for this run, made again here from the design's record, the census
     and S5.2's table (host/s5_6_states.py).
  2. **The design, from the log alone.** What can be said without the nets, and is held: a register reads back what
     was written to it; with the address register at zero and no cell turned over every output is zero, and with all
     six bits at one every output is one; `ONE` reads its own number, and over it one where all outputs are one, zero
     where all are zero, **one after the write that turns its LUT over and zero after the write that turns it back**;
     the turned LUT reads one in its word of outputs, and after the write back both words are zero; the die's number
     is said to be in, has nothing above its 57 bits, and reads the same every time; the counter goes on. Nothing is
     taken from what the list expects.
  3. **Part 1, the frames**: by S5.2's table, what each of the 64 LUTs holds, read out of the frames — which must be the
     member's digit in every one. So which member is loaded is taken from the device, and the table is held under a
     design it was not made with. The frames themselves are held to nothing: no run read them under this design
     before.
     **Part 2, the frames**: every frame of both states is the frame part 1 read for its address with the same member.
  4. **Part 2, at each write**: both frames of the readings A, B and C are what part 1 read but for the one bit that
     stands turned over — in C after a write over, in A and B before a write back. The bit at the place, as reading B
     has it, is what the table and the member say.
  5. **The table**. Part 1: a line for each turn of a bit of the register — the 64 outputs as read. Part 2: a line a
     LUT — its two writes, the bit before and after each, what `ONE` said, the 64 outputs with it turned over and
     after it was turned back. A LUT *follows* if its two writes were whole and as listed, the bit was as it must be
     four times, `ONE` said one and then zero, its own output read one, and all outputs read zero afterwards.
  6. The five registers: before and after alike (the stage's judge); IDCODE and CTL0 as S3.0 read them under s2a, and
     COR1 as S4.0 did, since the prober holds a write to those words. STAT and COR0 were never read under s5b before
     part 1: in part 1 they are set down beside what they read under s2a; in part 2 beside what run 0 of part 1 read,
     and the die's number likewise. Held to nothing here: the chain halts where they differ (host/s5_6_chain.py).
  7. Every status word, the two bits that record an edge of INIT among them.
  8. **Bit 5 of the status.** Part 1 sets down where it showed, and beside it what the map of the check bits
     (host/check_word.py; section 18) says of the frames as read. Part 2 is held to what is said beforehand: after a
     read the bit shows if one of the frames read has other check bits than its content gives — the contents asked
     being part 1's with the bit that stands turned over, and not what the run read. Where the map can say nothing
     the verdict lists the record. A run in which the bit is not as said is not failed for it: the chain does not go
     on.

No database is read, the design's nets are not read, and nothing is graded."""
from __future__ import annotations

import json
import struct
import sys
import zlib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import check_word  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_judge as J  # noqa: E402
import s5_6_states as st6  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402
from s1b0_judge import DATA  # noqa: E402
from s4_judge import ERR_MASK, FRAME, PCFG_DONE, REC, STAGE  # noqa: E402,F401
from s5_4_judge import says_of_bit_5  # noqa: E402
from s5_5_judge import bits_between, named, with_bits  # noqa: E402

# How many accesses the log of a run has room for. Written here and not worked out from the plan when this module is
# loaded; a test holds them to what the plans give.
LOG_ACCESSES = {st6.AS_LOADED: 360, st6.TURNS: 265}
LISTED = J.BITS_LISTED
PART_1 = ROOT / "evidence" / "s5_6a_17A6"                # where the runs of part 1 are stored, and what their chain wrote
FOUND_BY_PART_1 = "as_loaded.json"
DNA_BITS = 57


class Layout:
    """What the run script asks of the judge of a set: the layout of the run's result, and the judging of it."""

    def __init__(self, kind: str, which) -> None:
        self.KIND, self.RUN = kind, which               # a member's name in part 1, the number of the run in part 2
        self.STAGE, self.REC, self.PCFG_DONE, self.ERR_MASK = STAGE, REC, PCFG_DONE, ERR_MASK
        self.LOG_ACCESSES = LOG_ACCESSES[kind]
        self.HDR = 64 + 16 + 2 * self.LOG_ACCESSES
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge_run(words, known, planned, self.KIND, self.RUN)


SETS = {**{st6.set_of(m): Layout(st6.AS_LOADED, m) for m in st6.MEMBERS}, **{st6.set_name(r): Layout(st6.TURNS, r) for r in range(st6.RUNS)}}


def frames_of(words: list[int]) -> dict[int, tuple]:
    """The frames the one state of a run of part 1 read, by address, from the raw words of its result: the records
    after the reference frame and the five registers, as many as the list has reads."""
    if len(words) < 64:
        raise ValueError("not the result of a run: it has no header and no parameters")
    par, hdr = words[32:64], words[7]
    n_list = par[16]
    if words[2] != 1 or par[7] != 1 or par[J.P_WRITES] or words[3] != 2 + 2 * st.REGS + n_list or len(words) != hdr + words[3] * REC:
        raise ValueError("not the result of a run of one state and no write that went through")
    out: dict[int, tuple] = {}
    for k in range(n_list):
        at = hdr + (1 + st.REGS + k) * REC
        r = words[at:at + REC]
        if r[1] != 0 or r[2] != 0 or r[12] != 0 or r[15] != k or not 1 <= r[14] <= (REC - DATA) // FRAME - 1:
            raise ValueError(f"record {1 + st.REGS + k} of the stored result is not read {k} of its state, read cleanly")
        for j in range(r[14]):
            if r[0] + j in out:
                raise ValueError(f"the stored result has {r[0] + j:#010x} twice")
            out[r[0] + j] = tuple(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)])
    return out


@lru_cache(maxsize=8)
def stored_as_loaded(directory: Path, member: str) -> dict:
    """The frames the stored run of part 1 read with this member: {"frames": address -> words, "from": its name}. The
    run is a passing run of the member's set whose result is the board's."""
    k = st6.member_of(member)
    d = directory / f"run{k:02d}"
    try:
        rec, raw = json.loads((d / "run.json").read_text()), (d / "result.bin").read_bytes()
    except (OSError, ValueError) as e:
        raise ValueError(f"the run of part 1 with {member} is not stored ({named(d)})") from e
    if (rec.get("stage"), rec.get("verdict")) != (st6.set_of(member), "PASS") or len(raw) % 4 or f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}" != rec.get("board_crc32"):
        raise ValueError(f"the stored run {named(d)} is no passing run of {member}, or its result is not the board's")
    return {"frames": frames_of(list(struct.unpack("<%dI" % (len(raw) // 4), raw))), "from": [named(d)]}


def found_by_part_1(directory: Path) -> dict:
    """What the chain of part 1 wrote when it was complete: STAT, COR0 and the die's number as its run 0 read them."""
    try:
        found = json.loads((directory / FOUND_BY_PART_1).read_text())
    except (OSError, ValueError) as e:
        raise ValueError(f"part 1 of S5.6 is not stored complete ({named(directory / FOUND_BY_PART_1)})") from e
    first = found.get("in_run_0") if isinstance(found, dict) else None
    if not isinstance(first, dict) or any(not isinstance(first.get(n), str) for n in ("STAT", "COR0", "DNA")):
        raise ValueError(f"{named(directory / FOUND_BY_PART_1)} does not say what STAT, COR0 and the die's number read in run 0")
    return {n: first[n] for n in ("STAT", "COR0", "DNA")}


def held_by(frames: dict, entries: list[dict]) -> list[int | None]:
    """What each of the 64 LUTs holds, read out of frames by the table: a word a LUT, bit a the content of address a;
    None for a LUT of which a frame is missing."""
    out: list[int | None] = []
    for lut in range(st6.LUTS):
        word: int | None = 0
        for e in entries[st6.DEPTH * lut: st6.DEPTH * (lut + 1)]:
            if e["address"] not in frames:
                word = None
                break
            word |= ((frames[e["address"]][e["word"]] >> e["bit"] & 1) ^ int(e["inverted"])) << e["lut_address"]
        out.append(word)
    return out


def hex64(value: int | None) -> str | None:
    return None if value is None else f"{value:016x}"


def step(c: dict, kind: str, which) -> dict:
    """What a run is held to beyond the stage: `which` the member (part 1) or the number of the run (part 2)."""
    out, known, par, log, recs, todo = c["out"], c["known"] or {}, c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, block, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["block"], c["writes"]
    bad = out["problems"].append
    turns = kind == st6.TURNS

    # ---- 1. the lists and the block: the step's own, from the design's record, the census and S5.2's table
    plan, cells = None, []
    if not all(k in known for k in ("registers", "census", "table")):
        bad("the design's record, the census, or S5.2's table was not given: the run cannot be held to the step's plan")
    else:
        try:
            plan = st6.plan(which, known, known["census"], known["table"]) if turns else st6.plan_as_loaded(which, known, known["census"], known["table"])
            cells = st6.entries_of(known, known["table"])
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            plan = None
            bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    base = known.get("as_loaded_in_part_1") if turns else None
    if turns and (not isinstance(base, dict) or not base.get("frames")):
        base = None
        bad("the frames part 1 read of the member were not given: no frame can be held to them")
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

    # ---- 2. the design from its own side: every reading again from the log, held to what can be said of any nets
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    write_at: dict[int, int] = {}                         # entry of the write list -> the access before which its write stands
    outputs: list[dict] = []                              # every reading of a word of outputs: where in the log, the address, the word, what stood turned over, the value
    one_said: list[dict] = []                             # every reading of ONE
    numbers: list[int | None] = []                        # every reading of the die's number, whole
    if plan is not None:
        reg = st9.registers(known)
        place_of = {(e["address"], e["word"], e["bit"]): e for e in cells if e["lut_address"] == 0}
        events = []
        at = 1
        for item in todo:
            if item[0] == "pl":
                at = item[2]
            elif item[0] == "write":
                far, flip = block["entries"][item[1]]
                write_at[item[1]] = at
                events.append((at, item[1], (far, flip >> 8, flip & 0xFF)))
        over: dict[int, int] = {}                         # the LUTs that stand turned over at address 0 -> the entry that turned them
        chosen = address = one = low = None
        due = stood = 0
        counter: list[int] = []
        for at in range(1, len(log)):
            word, value = log[at]
            addr, write = word & ~3, bool(word & 1)
            while due < len(events) and events[due][0] <= at:
                _, entry, where = events[due]
                due += 1
                if where not in place_of:
                    bad(f"write {entry} of the list turns over word {where[1]} bit {where[2]} of {where[0]:#010x}, which the table has as no cell at address 0 of a LUT of the design")
                elif place_of[where]["lut"] in over:
                    del over[place_of[where]["lut"]]
                else:
                    over[place_of[where]["lut"]] = entry
            after = f" — with LUT(s) {sorted(over)} turned over" if over else ""
            if addr in (reg["WORD"], reg["LUT_ADDR"]):
                was = chosen if addr == reg["WORD"] else address
                if write:
                    chosen, address = (value, address) if addr == reg["WORD"] else (chosen, value)
                elif value != was:
                    bad(f"PL access {at}: the register at {addr - PL_BASE:#04x} reads {value:#x}; {was} was written")
            elif addr == reg["ONE"]:
                if write:
                    one = value
                    continue
                says = value >> 31
                one_said.append({"at": at, "number": one, "address": address, "over": dict(over), "says": says})
                if one is None or value & ~st6.SAYS_ONE != one:
                    bad(f"PL access {at}: ONE reads {value:#010x}; the number written was {one}")
                elif address == st6.ALL and not over and says != 1:
                    bad(f"PL access {at}: LUT {one} gives zero with the address register at all ones: an input of it hangs on something that is neither the register nor a LUT of these")
                elif address == st6.ZERO and says != int(one in over):
                    bad(f"PL access {at}: LUT {one} gives {says} with the address register at zero" + (f" and its cell turned over by write {over[one]}: the design does not read "
                        "the write" if one in over else " and no cell of it turned over" + after))
            elif addr == reg["LUT_DATA"] and not write:
                if address is None or chosen is None or chosen >= st6.WORDS or address >= st6.DEPTH:
                    bad(f"PL access {at}: a reading of word {chosen} of the outputs at address {address}, which the log has not set")
                    continue
                outputs.append({"at": at, "address": address, "word": chosen, "over": dict(over), "value": value})
                mine = sum(1 << x % st6.WORD_LUTS for x in over if x // st6.WORD_LUTS == chosen)
                if address == st6.ALL and not over and value != st6.EVERY:
                    bad(f"PL access {at}: word {chosen} of the outputs reads {value:#010x} with the address register at all ones; every LUT gives one there, whatever the nets are")
                elif address == st6.ZERO and not over and value:
                    bad(f"PL access {at}: word {chosen} of the outputs reads {value:#010x} with the address register at zero; every LUT gives zero there, whatever the nets are")
                elif address == st6.ZERO and value & mine != mine:
                    bad(f"PL access {at}: word {chosen} of the outputs reads {value:#010x}{after}: a LUT that is turned over does not read one")
            elif addr == reg["DNA_LOW"] and not write:
                low = value
            elif addr == reg["DNA_HIGH"] and not write:
                if low is None:
                    bad(f"PL access {at}: the high half of the die's number is read and the low half was not read before it")
                elif not value & st6.IN:
                    bad(f"PL access {at}: the design does not say the die's number is in ({value:#010x})")
                    numbers.append(None)
                elif (value & ~st6.IN) >> (DNA_BITS - 32):
                    bad(f"PL access {at}: the high half of the die's number reads {value:#010x}: bits above the 57 are set")
                    numbers.append(None)
                else:
                    numbers.append((value & ~st6.IN) << 32 | low)
                low = None
            elif addr == reg["COUNT"] and not write:
                if counter and value == counter[-1]:
                    stood += 1
                    bad(f"PL access {at}: the counter read {value:#010x} twice running: the design's clock did not go on")
                elif counter and (value - counter[-1]) % 2 ** 32 > J.COUNTER_STEP_MAX:
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {value:#010x}: the design began again, or its clock is not the one it had{after}")
                counter.append(value)
            else:
                bad(f"PL access {at}: {'a write to' if write else 'a read of'} {addr:#010x}, which no run of this step makes")
        got = {n for n in numbers if n is not None}
        if len(got) > 1:
            bad(f"the die's number does not read the same every time: {sorted(f'{n:015x}' for n in got)}")
        pl.update(readings_of_a_word=len(outputs), readings_of_one=len(one_said), counter_readings=len(counter), counter_stood=stood,
                  counter_first=f"{counter[0]:#010x}" if counter else None, counter_last=f"{counter[-1]:#010x}" if counter else None,
                  counter_largest_step=max(((b - a) % 2 ** 32 for a, b in zip(counter, counter[1:])), default=None),
                  dna={"readings": len(numbers), "value": f"{next(iter(got)):015x}" if len(got) == 1 and None not in numbers and numbers else None})
    out["pl"] = pl

    # ---- 6. the five registers, and the words the run was given for three of them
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
            for got_ in registers[name]["values"]:
                if int(got_, 16) != int(held[name], 16):
                    bad(f"{name} reads {got_}; it read {held[name]} before")
        if int(in_s4_0, 16) >> 8 & 1 or any(int(got_, 16) >> 8 & 1 for got_ in registers["COR1"]["values"]):
            bad("RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made (docs/s4_plan.md, section 5)")
        out["registers_held_to"] = held
        out["registers_beside_s2a"] = {name: {"under_s2a": under[name], "here": sorted(registers[name]["values"]),
                                              "alike": all(int(v, 16) == int(under[name], 16) for v in registers[name]["values"])} for name in ("STAT", "COR0")}
    if turns:
        first = known.get("in_run_0_of_part_1")
        if not isinstance(first, dict) or any(not isinstance(first.get(name), str) for name in ("STAT", "COR0", "DNA")):
            bad("what STAT, COR0 and the die's number read in run 0 of part 1 was not given")
        else:
            beside = {name: {"in_run_0_of_part_1": first[name], "here": sorted(registers[name]["values"]),
                             "alike": bool(registers[name]["values"]) and all(int(v, 16) == int(first[name], 16) for v in registers[name]["values"])} for name in ("STAT", "COR0")}
            beside["DNA"] = {"in_run_0_of_part_1": first["DNA"], "here": pl.get("dna", {}).get("value"), "alike": pl.get("dna", {}).get("value") == first["DNA"]}
            out["beside_run_0_of_part_1"] = beside

    # ---- 3. the frames of every state
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames: dict = {"states_read": len(by_state), "frames_a_state": sum(m for _, m in reads), "other_than_they_must_be": [], "bits_other": 0}
    if plan is not None and not turns:                    # part 1: what the LUTs hold, by the table
        holds = held_by(by_state.get(0, {}), cells)
        want = list(plan["loaded"])
        other = [lut for lut in range(st6.LUTS) if holds[lut] != want[lut]]
        as_member = [m for m in st6.MEMBERS if list(st6.contents(m)) == holds]
        frames["the_luts_hold"] = {"by": "S5.2's table, from the frames read", "words": [hex64(w) for w in holds], "the_member_s": not other,
                                   "the_contents_of": as_member[0] if as_member else None, "luts_that_hold_otherwise": other[:LISTED]}
        if other and whole:
            first_other = other[0]
            bad(f"{len(other)} of the 64 LUTs hold otherwise than the member {which} by S5.2's table; LUT {first_other} ({cells[st6.DEPTH * first_other]['name']}, "
                f"{cells[st6.DEPTH * first_other]['position']}) holds {hex64(holds[first_other])}, the member has {hex64(want[first_other])}"
                + (f" — these are the contents of {as_member[0]}" if as_member else ""))
    if plan is not None and turns and base is not None:   # part 2: as part 1 read them
        frames["held_to"] = {"frames_part_1_read": len(base["frames"]), "from": base["from"]}
        for s in sorted(by_state):
            for far, frame in sorted(by_state[s].items()):
                if far not in base["frames"]:
                    bad(f"state {s}: part 1 did not read {far:#010x}"); continue
                bits = bits_between(frame, base["frames"][far])
                if bits:
                    frames["bits_other"] += len(bits)
                    if len(frames["other_than_they_must_be"]) < LISTED:
                        frames["other_than_they_must_be"].append({"state": s, "frame": f"{far:#010x}", "bits": len(bits), "listed": [{"word": w, "bit": b} for w, b in bits[:8]]})
                    bad(f"state {s}: the frame {far:#010x} differs in {len(bits)} bit(s) from what part 1 read with this member, and no cell stands turned over")
    for s in sorted(by_state):
        if set(by_state[s]) != {far + j for far, m in reads for j in range(m)} and whole:
            bad(f"state {s}: the frames read are not those of the list")
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")

    # ---- 4. the writes: each the one the list has in its place; the two frames of its readings; the bit at the place
    by_entry: dict[int, dict] = {}
    next_of = {w["address"]: w["next"] for w in plan["write"]} if plan else {}
    stand: set = set()
    readings_held = 0
    if plan is not None:
        if whole and (len(writes) != plan["writes"] or any(not w.get("whole") for w in writes)):
            bad(f"the run made {sum(1 for w in writes if w.get('whole'))} whole write(s); the step makes {plan['writes']}")
        for k, w in enumerate(writes):
            far, entry = int(w["address"], 16), w["entry"]
            by_entry[entry] = said = {"records": list(w["records"]), "whole": bool(w.get("whole")), "as_listed": False}
            if entry >= len(plan["write_list"]) or w["flip"] is None or (far, w["flip"]["word"] << 8 | w["flip"]["bit"]) != plan["write_list"][entry]:
                bad(f"write {entry} is at {w['address']} and turns over {w['flip']}; the step has no such write there"); continue
            said["as_listed"] = True
            word, bit = w["flip"]["word"], w["flip"]["bit"]
            n, back = plan["schedule"][entry]
            for k_, name in zip(w["records"][:2] + w["records"][3:4], "ABC"):
                got_ = recs[k_]["frames"]
                if recs[k_]["own"] != 0 or len(got_) != J.WS_FRAMES:
                    continue
                said[name.lower()] = got_[0][word] >> bit & 1
                standing = stand ^ {(far, word, bit)} if name == "C" else stand
                for j, f in enumerate((far, next_of[far])):
                    if base is None or f not in base["frames"]:
                        continue
                    readings_held += 1
                    differ = bits_between(got_[j], with_bits(base["frames"][f], [(w_, b_) for f_, w_, b_ in standing if f_ == f]))
                    if differ:
                        bad(f"write {entry}: reading {name} (record {k_}) has {f:#010x} other than it must be in {len(differ)} bit(s), word {differ[0][0]} bit {differ[0][1]} the first: "
                            "part 1's reading of it, with the bit that stands turned over")
            out["writes"][k].update(cell=n, lut=plan["cells"][n]["lut"], turns_it="back" if back else "over", bit_at_the_place_before=said.get("b"), bit_at_the_place_after=said.get("c"))
            due_bit = plan["cells"][n]["bit_before"] ^ int(back)
            if "b" in said and said["b"] != due_bit:
                bad(f"write {entry}: the bit at the place reads {said['b']} before it; by S5.2's table, the member and the writes before, it is {due_bit}")
            if "c" in said and said["c"] != 1 - due_bit:
                bad(f"write {entry}: the bit at the place reads {said['c']} after it; it was to be turned over to {1 - due_bit}")
            if w.get("whole"):
                stand ^= {(far, word, bit)}
    frames["frames_of_the_writes_readings_held"] = readings_held
    out["frames"] = frames

    # ---- 5. the run's table
    def all_64(over_: dict, address: int, first: int, beyond: int) -> int | None:
        """The 64 outputs as read between two places of the log, at an address, with just these LUTs turned over: both
        words, each read once; None otherwise."""
        got_ = [o for o in outputs if first <= o["at"] < beyond and o["address"] == address and o["over"] == over_]
        if sorted(o["word"] for o in got_) != list(range(st6.WORDS)):
            return None
        return sum(o["value"] << st6.WORD_LUTS * o["word"] for o in got_)

    table: list[dict] = []
    if plan is not None and turns:
        for n, cell in enumerate(plan["cells"]):
            x = cell["lut"]
            first_e, second_e = plan["schedule"].index((n, False)), plan["schedule"].index((n, True))
            first, second = by_entry.get(first_e, {}), by_entry.get(second_e, {})
            p1, p2 = write_at.get(first_e, len(log)), write_at.get(second_e, len(log))
            p3 = write_at.get(second_e + 1, len(log))
            turned, after = all_64({x: first_e}, st6.ZERO, p1, p2), all_64({}, st6.ZERO, p2, p3) if second_e + 1 in write_at else None
            if second_e + 1 not in write_at:                # the last LUT of the run: the readings after its write back, before the base readings
                rest = [o for o in outputs if o["at"] >= p2 and o["address"] == st6.ZERO and not o["over"]][:st6.WORDS]
                after = sum(o["value"] << st6.WORD_LUTS * o["word"] for o in rest) if sorted(o["word"] for o in rest) == list(range(st6.WORDS)) else None
            ones = [o["says"] for o in one_said if o["number"] == x and p1 <= o["at"] < p3]
            was = cell["bit_before"]
            row = {"site": cell["name"], "lut": x, "position": cell["position"], "address": f"{cell['address']:#010x}/{cell['word']}/{cell['bit']}",
                   "inverted": cell["inverted"], "loaded_with": cell["loaded"], "writes": [first_e, second_e],
                   "bit": {"before_the_first_write": first.get("b"), "after_the_first_write": first.get("c"),
                           "before_the_second_write": second.get("b"), "after_the_second_write": second.get("c")},
                   "one_said": ones, "outputs_turned_over": hex64(turned), "outputs_turned_back": hex64(after),
                   "records": {"first_write": first.get("records", []), "second_write": second.get("records", [])}}
            row["follows"] = bool(first.get("whole") and second.get("whole") and first["as_listed"] and second["as_listed"]
                                  and [first.get("b"), first.get("c"), second.get("b"), second.get("c")] == [was, 1 - was, 1 - was, was]
                                  and ones == [1, 0] and turned is not None and turned >> x & 1 and after == 0)
            table.append(row)
        follow = sum(1 for row in table if row["follows"])
        if whole and follow != len(table):
            first_not = next(row for row in table if not row["follows"])
            bad(f"{follow} of the run's {len(table)} LUTs follow; the first that does not is LUT {first_not['lut']} ({first_not['position']} of {first_not['site']}, "
                f"{first_not['address']})")
    elif plan is not None:
        end = next((i for i, item in enumerate(todo) if item[0] == "read"), None)
        frames_at = max((item[2] for item in todo[:end] if item[0] == "pl"), default=len(log)) if end is not None else len(log)
        for i, start, address in plan["turned_alone"]:
            table.append({"register_bit": i, "from": "zero" if start == st6.ZERO else "all ones", "address": address, "outputs": hex64(all_64({}, address, 1, frames_at))})
        if whole and any(row["outputs"] is None for row in table):
            bad("a turn of a bit of the register was not read in both words of outputs")
        base_readings = [o for o in outputs if o["address"] in (st6.ZERO, st6.ALL)]
        out["base"] = {"readings": len(base_readings), "as_said": all(o["value"] == (st6.EVERY if o["address"] == st6.ALL else 0) for o in base_readings),
                       "one_read_at": len(one_said), "one_as_said": all(o["says"] == int(o["address"] == st6.ALL) for o in one_said)}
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

    # ---- 8. bit 5: in part 2 held to what could be said beforehand; in part 1 set down
    said_of: dict[int, bool | None] = {}
    shown = out["bit_5"]["shown_after_records"]
    if plan is not None and turns and base is not None and check is not None:
        i, stand = 1, set()
        for item in todo:
            if item[0] == "reg":
                i += 1
            elif item[0] == "read":
                said_of[i] = says_of_bit_5(check, base["frames"], tuple(range(item[1], item[1] + item[2])), stand)
                i += 1
            elif item[0] == "write":
                far, flip = block["entries"][item[1]]
                both = (far, next_of.get(far))            # the two frames of each reading of a write
                said_of[i] = said_of[i + 1] = says_of_bit_5(check, base["frames"], both, stand)       # readings A and B
                stand ^= {(far, flip >> 8, flip & 0xFF)}
                said_of[i + 3] = says_of_bit_5(check, base["frames"], both, stand)                    # reading C
                i += st.WRITE_RECORDS
        due_here = [i for i, says in sorted(said_of.items()) if says and i < len(recs)]
        nothing = [i for i, says in sorted(said_of.items()) if says is None and i < len(recs)]
        out["bit_5"].update(said_to_show_after_records=due_here, nothing_said_of_records=nothing, shown_where_nothing_was_said=sorted(set(shown) & set(nothing)),
                            shown_where_it_was_said_not_to=sorted(set(shown) - set(due_here) - set(nothing)), not_shown_where_it_was_said=sorted(set(due_here) - set(shown)))
        out["bit_5"]["as_said"] = bool(said_of) and not (out["bit_5"]["shown_where_it_was_said_not_to"] or out["bit_5"]["not_shown_where_it_was_said"]
                                                         or out["bit_5"]["still_set_after_clearing"] or out["bit_5"]["cleared_after_records"] != shown)
    elif turns:
        out["bit_5"]["as_said"] = False
    if check is not None:                                 # the same asked of the frames as they were read
        of_reads = sorted({i for i in said_of if i < len(recs)} | {i for i, rec in enumerate(recs) if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0})
        by_read = {i: check.raises(recs[i]["frames"]) for i in of_reads if recs[i]["own"] == 0 and recs[i]["frames"]}
        out["bit_5"]["by_the_frames_read"] = {"records": len(by_read), "not_as_they_say": [i for i, says in by_read.items() if says is not None and says != (i in shown)],
                                              "nothing_said_of": [i for i, says in by_read.items() if says is None]}

    follow = sum(1 for row in table if row.get("follows"))
    out["run"] = {"step": "S5.6", "kind": kind, "member": plan["member"] if plan else None, "states": [s["name"] for s in plan["states"]] if plan else None,
                  "went_through": whole, "dna": pl.get("dna", {}).get("value"),
                  "what_it_cannot_show": "what hangs on what: no reading here is held to the design's nets, and a verdict says nothing of them; "
                                         "anything of a frame the run does not read; an input at any state but the base"}
    if turns:
        out["run"].update(run=which, luts=plan["luts"] if plan else None, sites=list(dict.fromkeys(row["site"] for row in table)),
                          written=[{"address": f"{w['address']:#010x}", "address_after": f"{w['next']:#010x}", "in_another_column": w["next_in_another_column"]}
                                   for w in (plan["write"] if plan else [])],
                          luts_turned=len(table), luts_that_follow=follow, bit_5_as_said=out["bit_5"]["as_said"])
    else:
        out["run"].update(the_luts_hold_the_member_s=frames.get("the_luts_hold", {}).get("the_member_s"), bits_of_the_register_turned=len(table))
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


def judge_run(words: list[int], known: dict | None, planned: list[int], kind: str, which) -> dict:
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: step(c, kind, which))


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[2] not in SETS:
        print(__doc__); return 2
    import s1a_run
    name = argv[2]
    try:
        words = J.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = SETS[name].judge(words, s1a_run.known_for(name), s1a_run.planned_words(s1a_run.set_of(name)))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
