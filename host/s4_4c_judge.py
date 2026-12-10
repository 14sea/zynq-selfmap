#!/usr/bin/env python3
"""Judge a result of a run of S4.4c or S4.4d on the host — docs/s4_plan.md, sections 49 and 50.

    s4_4c_judge.py <result.bin> place <run>     judge the result of that run (1 to 4) of S4.4c; prints the verdict as JSON
    s4_4c_judge.py <result.bin> shift <run>     the same for a run of S4.4d

The run is one of stage 10, and everything the stage's judge holds of a result it holds of this one (host/s4_judge.py,
`judge`, used here and not changed): the sizes, the parameters echoed, the gates, every record from its raw words, the
log walked against the list, every write — the stream made again from reading B and the write list, A against B, C
against what was sent, STAT — and what all that implies for the header.

Then the step, which is this file. A run shifts 32 zeros into the design's four shift registers, turns one place of
theirs over by a write, and then either turns it back by a second write (S4.4c) or shifts (S4.4d)
(host/s4_4c_states.py). **What the write does is what the run asks, so most of what follows a write is set down and
not held.** Held, as in every run of S4:

  1. **The lists and the block are the step's own** for this run of this part, made again here from the design's
     record, the census and what S2.3 and S2.4 stored.
  2. **The base**: every frame the first state read is the frame the stored runs of S2.4, part 1, have for its
     address with the registers all zero; every reading of the registers' outputs before the write is zero, by the
     log; at the first write the bit at the place, as reading B has it, is what such a place holds over an output
     that is zero.
  3. **The design, from the log alone**, as far as nothing is asked of it: the RAM as loaded; the count — as many
     shifts as the log has made, and no write by user logic; only zeros shifted in; the counter going on; the shifts
     made when each state's frames are read.
  4. **A run of S4.4d ends at the base**: after the 32 shifts of its last state the frames are the stored ones again
     and every output reads zero — S2.4 has every place following its output once shifted.
  5. The five registers before and after, the words the run was given for three of them, the edges of INIT.

Set down, and no problem whatever it is — the outcomes section 49 lists beforehand:

  * **what the design read** of the registers' outputs in every set of readings after the write: which outputs read
    otherwise than before it, each seen from the output whose place was written;
  * **every bit of every frame that is other than the base**, state by state, each named by S2.4's map: the place
    written, another place of its output, a place of another output, or no place of the map;
  * the bit at the place in readings A, B and C of each write, and whether reading C differs from reading B in that
    one bit;
  * in S4.4c, whether the frames and the outputs are the base again after the write back.

**A stop at reading C** (reading C is not what was sent: the place did not take the write, or did not keep it, or
something else in the two frames moved with it — another place of the same output, where one lies in those two
frames: docs/s4_plan.md, section 59) **is an outcome section 49 names, and still a stop** (section 50, point 6):
nothing is written after it, the verdict is FAIL with that one line, the run says `a_named_outcome`, and each bit in
which reading C is not what was sent is named by the map. The board is to be switched off and on. A stop with
anything else wrong is not that outcome, and is said as any run that did not complete.

**Bit 5 of the status, by what each record delivered** (section 49, the rule; section 50, point 4): for every read of
the list and every reading A, B and C, each frame is counted against the stored frame of its address — the places at
which it is other. None in any frame: said quiet. One, two or three in some frame: said raised. Otherwise — four or
more in a frame and none with one to three — nothing is said, and the verdict lists the record. A run in which bit 5
is not as said is not failed for that; the verdict says so (`bit_5_as_said`), and no further run is made before the
owner has read it.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_states as st9  # noqa: E402
import s2_4_states as st24  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_4c_states as stc  # noqa: E402
import s4_judge as J  # noqa: E402
from s4_3_judge import bits_between, named  # noqa: E402  what S4.3's judge says of a path and of two frames
from s4_judge import ERR_MASK, FRAME, PCFG_DONE, REC, STAGE  # noqa: E402,F401
from s1b0_judge import DATA  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402

# How many accesses the log of a run of each part has room for — the prober's own first, then every access of the run's
# list. Written here and not worked out from the plan when this module is loaded: the run script loads every judge, and
# a plan that cannot be made must fail what uses the plan, not everything that names a stage. A test holds both to what
# the plan gives for the stored map (tests/test_s4_4c_host.py).
LOG_ACCESSES = {stc.PLACE: 1203, stc.SHIFT: 1626}
STEP = {stc.PLACE: "S4.4c", stc.SHIFT: "S4.4d"}
BITS_LISTED = J.BITS_LISTED
NEVER = "a run of S4.4c or S4.4d"
# The counter's step between two readings (docs/s4_plan.md, section 17, point 1, and section 54). A run of either part
# reads between the two readings around a state what the four of S4.4b read there, the two columns S4.1 read — 72
# frames on the device — and is held to the bound the four was held to: on the board the four's largest step was
# 3,475,797 (evidence/s4_4b_17A6), under 2^24. The shifts, the writes and their readings stand between other readings,
# and are a few frames' worth.
COUNTER_STEP_MAX = J.COUNTER_STEP_MAX
QUIET_BELOW, SAID_BELOW = 1, 4                          # places a frame is other than stored: none, quiet; fewer than four, raised; four or more, nothing said


class Layout:
    """What the run script asks of the judge of a set: the layout of the run's result, and the judging of it."""

    def __init__(self, kind: str, run: int) -> None:
        self.KIND, self.RUN = kind, run
        self.STAGE, self.REC, self.PCFG_DONE, self.ERR_MASK = STAGE, REC, PCFG_DONE, ERR_MASK
        self.LOG_ACCESSES = LOG_ACCESSES[kind]
        self.HDR = 64 + 16 + 2 * self.LOG_ACCESSES
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge_run(words, known, planned, self.KIND, self.RUN)


SETS = {stc.set_name(kind, run): Layout(kind, run) for kind in stc.KINDS for run in range(1, stc.RUNS + 1)}


def stored_all_zero(directory: Path) -> dict:
    """Every frame the stored runs of S2.4, part 1, have, by address: read under s2a with the four shift registers
    shifted to all zero, then to all one, then to all zero again. What is given for an address is its frame in the
    first of those states, which must be its frame in the last. From the raw words of each run. A run that is no
    passing run or no run of that part, a result that is not the board's, a frame read in fewer than two states or
    not the same in the first and the last, an address in two runs: refused."""
    frames: dict[int, list[int]] = {}
    runs = []
    for d in sorted(directory.glob("run[0-9][0-9]")):
        if not (d / "list.bin").is_file():
            continue
        rec = json.loads((d / "run.json").read_text())
        result = (d / "result.bin").read_bytes()
        if rec.get("verdict") != "PASS" or rec.get("stage") != "s2_4f" or len(result) % 4 or f"{zlib.crc32(result) & 0xFFFFFFFF:08x}" != rec.get("board_crc32"):
            raise ValueError(f"a stored run of S2.4, part 1 ({named(d)}) is no passing run of that part, or its result is not the board's")
        words = list(struct.unpack("<%dI" % (len(result) // 4), result))
        if len(words) < 8:
            raise ValueError(f"a stored result of S2.4, part 1 ({named(d)}) has no header")
        hdr, n = words[7], words[3]
        here: dict[int, list[list[int]]] = {}
        for i in range(n):
            r = words[hdr + i * REC: hdr + (i + 1) * REC]
            if len(r) == REC and r[1] == 0 and r[2] == 0 and r[15] < 0x100 and 1 <= r[14] <= 3:
                for j in range(r[14]):
                    here.setdefault(r[0] + j, []).append(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)])
        for far, seen in here.items():
            if far in frames:
                raise ValueError(f"two stored runs of S2.4, part 1, read {far:#010x}")
            if len(seen) < 2 or seen[0] != seen[-1] or len(seen[0]) != FRAME:
                raise ValueError(f"the stored run of S2.4, part 1 ({named(d)}) does not have {far:#010x} read the same in its first state and its last")
            frames[far] = seen[0]
        runs.append(named(d))
    if not frames:
        raise ValueError(f"no stored run of S2.4, part 1, in {directory}")
    return {"frames": frames, "from": runs}


def said_of(delivered: list[tuple[int, list[int]]], stored: dict) -> tuple[bool | None, list[int | None]]:
    """What is said of bit 5 after a record that delivered these frames — (address, the 101 words as read) each: True
    raised, False quiet, None nothing said — and for each frame the number of places at which it is other than the
    frame stored for its address (None where no frame is stored for it, or one of another length: nothing is said of
    such a record)."""
    counts: list[int | None] = []
    for far, frame in delivered:
        base = stored.get(far)
        counts.append(len(bits_between(frame, base)) if isinstance(base, list) and len(base) == FRAME == len(frame) else None)
    if not counts or any(n is None for n in counts):
        return None, counts
    if any(QUIET_BELOW <= n < SAID_BELOW for n in counts):
        return True, counts
    return (False if all(n < QUIET_BELOW for n in counts) else None), counts


def seen_from(place: dict, register: int, output: int) -> str:
    """An output of a register, seen from the output whose place a run writes."""
    if register != place["register"]:
        return "the same output of another register" if output == place["output"] else "another output of another register"
    return {0: "the output itself", 1: "the next output of the register", -1: "the output before it"}.get(output - place["output"], "another output of the register")


def step(c: dict, kind: str, index: int) -> dict:
    """What run `index` of the part `kind` is held to beyond the stage, and what is set down of it."""
    out, known, par, log, recs, todo = c["out"], c["known"], c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, block, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["block"], c["writes"]
    bad = out["problems"].append

    # ---- 1. the lists and the block: the step's own for this run, from the design's record, the census and what S2 stored
    plan = None
    try:
        if known and all(k in known for k in ("registers", "census", "ram_map", "srl_map")):
            plan = stc.plan(kind, index, known, known["census"], known["ram_map"], known["srl_map"])
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
        bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if plan is None:
        if not any("the plan of the step" in p for p in out["problems"]):
            bad("the design's record, the census, or what S2.3 and S2.4 stored was not given: the run cannot be held to the step's plan")
    else:
        if reads != plan["reads"]:
            bad("the list of reads is not the one the step has")
        if entries != [(k_, a - PL_BASE if k_ != st.A_MARK else 0, v) for k_, a, v in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this part")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != plan["wblk"]:
            bad("the write block is not the one the step has for this run: the one address, the one place, its flip")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        if par[J.P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))
    place = plan["place"] if plan is not None else None

    # ---- S2.4's map by place: (address, word, bit) -> what the map has there
    where: dict[tuple[int, int, int], dict] = {}
    if plan is not None:
        where = {(p["address"], p["word"], p["bit"]): p for places in stc.places_of(known["srl_map"]).values() for p in places}

    def what_is(far: int, word: int, bit: int) -> dict:
        """A bit of a frame, named by S2.4's map and seen from the place the run writes. Asked only where the plan was made."""
        at = {"frame": f"{far:#010x}", "word": word, "bit": bit}
        p = where.get((far, word, bit))
        if p is None:
            return dict(at, cell=None, what="no place of the map")
        if (far, word, bit) == (place["address"], place["word"], place["bit"]):
            return dict(at, cell=p["cell"], what="the place written")
        of = ("another place of " if p["cell"] == place["cell"] else "a place of ") + seen_from(place, p["register"], p["output"])
        return dict(at, cell=p["cell"], register=p["register"], output=p["output"], inverted=p["inverted"], what=of)

    # ---- 3. the design from its own side: every reading again from the log. Where in the log a write of the schedule
    #         stands, and where the frames of a state are read, by the schedule — nothing from what the list expects.
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    sets: list[dict] = []                                 # every set of readings of the registers' outputs: where it stands, and what was read
    shifts_at_frames: dict[int, int] = {}                 # the shifts the log has when the frames of a state are read
    if plan is not None:
        reg = st9.registers(known)
        events: list[tuple[int, str, int]] = []
        at_ = 1
        for item in todo:
            if item[0] == "pl":
                at_ = item[2]
            elif item[0] == "read" and item[4] == 0:
                events.append((at_, "frames", item[3]))
            elif item[0] == "write":
                events.append((at_, "write", item[1]))
            elif item[0] == "pass":
                events.append((at_, "end", item[1]))
        due = 0
        writes_before = ended = 0
        frames_read: set[int] = set()
        ram_addr = srl_addr = None
        shifts = 0
        counter: list[int] = []
        stood = 0
        back: list[int] = []
        now: dict | None = None                           # the set of readings being read

        def come_to(k_: int) -> None:
            nonlocal due, writes_before, ended, now
            while due < len(events) and events[due][0] <= k_:
                _, what, n_ = events[due]
                due += 1
                now = None
                if what == "write":
                    writes_before += 1
                elif what == "end":
                    ended += 1
                else:
                    frames_read.add(n_)
                    shifts_at_frames[n_] = shifts

        for k_ in range(1, len(log)):
            word, value = log[k_]
            addr, write = word & ~3, bool(word & 1)
            come_to(k_)
            if addr == reg["RAM_ADDR"] and write:
                ram_addr = value
            elif addr == reg["SRL_ADDR"] and write:
                srl_addr = value
            elif addr == reg["SRL_DATA"] and write:
                shifts += 1
                if value:
                    bad(f"PL access {k_}: {value:#x} shifted into the registers; {NEVER} shifts in zero only")
            elif addr == reg["RAM_DATA"] and not write:
                if ram_addr is None or ram_addr >= st9.DEPTH:
                    bad(f"PL access {k_}: the RAM read at an address ({ram_addr}) the log has not set")
                elif value != st9.base()[ram_addr]:
                    bad(f"PL access {k_}: the RAM reads {value:#x} at address {ram_addr}; the design loads {st9.base()[ram_addr]:#x}, and {NEVER} writes no cell of it")
            elif addr == reg["SRL_DATA"] and not write:
                if srl_addr is None or srl_addr >= st9.SRL_DEPTH:
                    bad(f"PL access {k_}: the shift registers read at an address ({srl_addr}) the log has not set")
                else:
                    if now is None:
                        now = {"first_access": k_, "state": ended, "after_the_frames": len(frames_read) > ended, "writes_before": writes_before,
                               "shifts_before": shifts, "read": {}}
                        sets.append(now)
                    now["read"][srl_addr] = value
            elif addr == reg["WRITES"] and not write:
                if value != shifts << 16:
                    bad(f"PL access {k_}: the design counted {value & 0xFFFF} write(s) of the RAM and {value >> 16} shift(s); the log has {shifts} shift(s) before it, "
                        "and no write of the RAM")
            elif addr == reg["COUNT"] and not write:
                if counter and value == counter[-1]:
                    stood += 1
                    bad(f"PL access {k_}: the counter read {value:#010x} twice running: the design's clock did not go on")
                elif counter and (value - counter[-1]) % 2 ** 32 > COUNTER_STEP_MAX:
                    back.append(k_)
                    bad(f"PL access {k_}: the counter read {counter[-1]:#010x} and then {value:#010x} — "
                        + ("it went back" if value < counter[-1] else f"it went on by {value - counter[-1]}, more than {COUNTER_STEP_MAX}")
                        + ": the design began again, or its clock is not the one it had" + (f" — after {writes_before} write(s) of a place" if writes_before else ""))
                counter.append(value)
            else:
                bad(f"PL access {k_}: {'a write to' if write else 'a read of'} {addr:#010x}, which no run of this step makes")
        come_to(len(log))                                 # what the schedule has where the log ends: the frames of a state at which a run stopped
        pl.update(counter_readings=len(counter), counter_stood=stood, counter_not_a_step_at=back,
                  counter_first=f"{counter[0]:#010x}" if counter else None, counter_last=f"{counter[-1]:#010x}" if counter else None,
                  counter_largest_step=max(((b - a) % 2 ** 32 for a, b in zip(counter, counter[1:])), default=None),
                  shifts=shifts, sets_of_readings_of_the_registers=len(sets),
                  shifts_when_the_frames_of_each_state_are_read=[shifts_at_frames[k] for k in sorted(shifts_at_frames)])
        for k in sorted(shifts_at_frames):
            if k < len(plan["states"]) and shifts_at_frames[k] != plan["states"][k]["shifts"]:
                bad(f"state {k}: the log has {shifts_at_frames[k]} shift(s) when its frames are read; the step's state has {plan['states'][k]['shifts']}")
    out["pl"] = pl

    # ---- what the design read of the registers' outputs, set by set: zero everywhere, or which outputs not
    read_sets: list[dict] = []
    read_one: dict[int, set[tuple[int, int]]] = {}       # state -> every output that read one in a set of its readings, none left out
    last_state = len(plan["states"]) - 1 if plan is not None else None
    for s in sets:
        turned = [{"register": k, "output": a, "seen_from_the_place": seen_from(place, k, a), "cell": st24.number(k, a)}
                  for a in sorted(s["read"]) for k in range(st24.REGISTERS) if s["read"][a] >> k & 1]
        other = sorted(a for a, v in s["read"].items() if v >> st24.REGISTERS)
        state = s["state"]
        row = {"first_access": s["first_access"], "state": state, "after_the_frames": s["after_the_frames"], "writes_before": s["writes_before"],
               "shifts_before": s["shifts_before"], "outputs_read": len(s["read"]), "outputs_that_read_one": turned[:BITS_LISTED], "how_many_read_one": len(turned)}
        read_sets.append(row)
        read_one.setdefault(state, set()).update((o["register"], o["output"]) for o in turned)
        if other:
            bad(f"PL access {s['first_access']} on: the shift registers read a word with a bit above their four at address(es) {other[:8]}")
        if s["writes_before"] == 0 and turned:           # 2. the base, by the log: zero at every address before anything is written
            bad(f"PL access {s['first_access']} on: before any write {len(turned)} output(s) of the registers read one after {s['shifts_before']} shifts of zero; "
                f"the first is register {turned[0]['register']}, output {turned[0]['output']}")
        if kind == stc.SHIFT and state == last_state and turned:   # 4. S4.4d ends at the base
            bad(f"PL access {s['first_access']} on: after {s['shifts_before']} shifts {len(turned)} output(s) of the registers read one; shifted through, every "
                f"output is zero again — the first is register {turned[0]['register']}, output {turned[0]['output']} ({turned[0]['seen_from_the_place']})")
    out["the_design_read"] = read_sets

    # ---- 5. the five registers, and the words the run was given for three of them
    registers = J.registers_of(c["seen"], bad, whole)
    out["registers"] = registers
    under = known.get("registers_under_s2a") if isinstance(known, dict) else None
    held: dict = {}
    if not isinstance(under, dict) or any(not isinstance(under.get(name), str) for name in ("IDCODE", "CTL0", "STAT", "COR0")):
        bad("what IDCODE, CTL0, STAT and COR0 read under this design in S3.0 was not given: the registers cannot be held to it")
    else:
        for name in ("IDCODE", "CTL0", "STAT", "COR0"):
            got = registers[name].get("value")
            held[name] = under[name]
            if got is not None and int(got, 16) != int(under[name], 16):
                bad(f"{name} reads {got}; under this design S3.0 read {under[name]}")
        if par[J.P_IDCODE] != int(under["IDCODE"], 16) & J.ID_MASK:
            bad(f"the IDCODE word the run was given is {par[J.P_IDCODE]:08x}; what S3.0 read, without its four highest bits, is {int(under['IDCODE'], 16) & J.ID_MASK:08x}")
        if par[J.P_CTL0] != int(under["CTL0"], 16):
            bad(f"the CTL0 word the run was given is {par[J.P_CTL0]:08x}; S3.0 read {under['CTL0']}")
    in_s4_0 = known.get("cor1_in_s4_0") if isinstance(known, dict) else None
    if not isinstance(in_s4_0, str):
        bad("what COR1 read in S4.0 was not given: a run that writes is held to it")
    else:
        if par[J.P_COR1] != int(in_s4_0, 16):
            bad(f"the COR1 word the run was given is {par[J.P_COR1]:08x}; S4.0 read {in_s4_0}")
        if int(in_s4_0, 16) >> 8 & 1:
            bad("COR1 as S4.0 read it has RBCRC_EN set: no run that writes is made under it (docs/s4_plan.md, section 5)")
        for got in registers["COR1"]["values"]:           # every value this run read, also in a run that never came to a write
            if int(got, 16) != int(in_s4_0, 16):
                bad(f"COR1 reads {got}; S4.0 read {in_s4_0}" + (" — RBCRC_EN IS SET: the device reads itself back in the background, and S4 stops (docs/s4_plan.md, section 5)"
                                                                   if int(got, 16) >> 8 & 1 else ""))
        held["COR1"] = in_s4_0
    out["registers_held_to"] = held

    # ---- the frames, against what S2.4 stored with the registers all zero: the base
    stored = known.get("frames_all_zero") if isinstance(known, dict) else None
    base: dict = stored.get("frames") if isinstance(stored, dict) and isinstance(stored.get("frames"), dict) else {}
    if not base:
        bad("the frames the stored runs of S2.4, part 1, have with the registers all zero were not given: the frames of the run cannot be held to them")
    frames: dict = {"states_read": 0, "frames_a_state": sum(m for _, m in reads), "against_the_base": 0, "states": [],
                    "all_zero_from": stored.get("from") if isinstance(stored, dict) else None}
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames["states_read"] = len(by_state)
    other_than_base: dict[int, list[tuple[int, int, int]]] = {}
    if plan is not None and base:
        for s in sorted(by_state):
            differ: list[tuple[int, int, int]] = []
            for far in sorted(by_state[s]):
                if not isinstance(base.get(far), list) or len(base[far]) != FRAME:
                    bad(f"state {s}: the stored runs of S2.4, part 1, have no frame of {far:#010x}, and its reading cannot be held to one")
                    continue
                frames["against_the_base"] += 1
                differ += [(far, w, b) for w, b in bits_between(by_state[s][far], base[far])]
            other_than_base[s] = differ
            name = plan["states"][s]["name"] if s < len(plan["states"]) else None
            frames["states"].append({"state": s, "name": name, "frames": len(by_state[s]), "bits_other_than_the_base": len(differ),
                                     "listed": [what_is(*x) for x in differ[:BITS_LISTED]]})
            if s and 0 in by_state and set(by_state[s]) != set(by_state[0]):
                bad(f"state {s}: the frames read are not those state 0 read")
            if differ and name in (stc.BASE, stc.THROUGH):  # 2. the base is the stored frames; 4. and so is the end of a run of S4.4d
                first = what_is(*differ[0])
                bad(f"state {s} ({name}): {len(differ)} bit(s) of the frames are not as S2.4 stored them with the registers all zero; the first is "
                    f"{first['frame']} word {first['word']} bit {first['bit']} ({first['what']})")
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")
    out["frames"] = frames

    # ---- the writes: each the one the write list has in its place; the bit at the place in readings A, B and C
    table_writes: list[dict] = []
    for k, w in enumerate(writes):
        due_far, due_flip = plan["write_list"][w["entry"]] if plan is not None and w["entry"] < len(plan["write_list"]) else (None, None)
        if plan is not None and (due_far is None or int(w["address"], 16) != due_far or w["flip"] != {"word": due_flip >> 8, "bit": due_flip & 0xFF}):
            bad(f"write {w['entry']} is at {w['address']} and turns over {w['flip']}; the step has no such write there")
        said: dict = {"entry": w["entry"], "state": w["state"], "records": list(w["records"]), "whole": bool(w.get("whole"))}
        table_writes.append(said)
        if w["flip"] is None or len(w["records"]) < 2 or "b_is_a" not in w:
            continue
        if not recs[w["records"][0]]["frames"] or not recs[w["records"][1]]["frames"]:     # a record that says it read no frame: the stage's judge has said so
            continue
        word, bit = w["flip"]["word"], w["flip"]["bit"]
        b_frames = recs[w["records"][1]]["frames"]
        said["a"] = recs[w["records"][0]]["frames"][0][word] >> bit & 1
        said["b"] = out["writes"][k]["bit_at_the_place_before"] = b_frames[0][word] >> bit & 1
        if place is not None and w["entry"] == 0 and said["b"] != place["bit_before"]:      # 2. the base, at the place
            bad(f"write 0: the bit at the place reads {said['b']} before it; over an output that is zero a place that reads "
                f"{'inverted' if place['inverted'] else 'as it is'} holds {place['bit_before']}")
        if len(w["records"]) >= 4 and "c_is_what_was_sent" in w:
            c_frames = recs[w["records"][3]]["frames"]
            said["c"] = out["writes"][k]["bit_at_the_place_after"] = c_frames[0][word] >> bit & 1
            differ_c = [(j, wd, b_) for j in range(J.WS_FRAMES) for wd, b_ in bits_between(c_frames[j], b_frames[j])]
            out["writes"][k]["bits_in_which_c_is_not_b"] = len(differ_c)
            said["c_is_b_but_for_the_bit"] = differ_c == [(0, word, bit)]
            said["c_is_what_was_sent"] = w["c_is_what_was_sent"]

    # ---- a stop at reading C: which bits of the two frames are not what was sent, each named by the map. The list is
    #      cut short (BITS_LISTED); whether the place itself is as sent is read off the frames: what was sent there is
    #      what reading B had, turned over (review of 8171fba).
    stop_at_c = None
    stopped = [w for w in writes if w.get("c_is_what_was_sent") is False]
    if stopped and place is not None:
        w = stopped[0]
        far = int(w["address"], 16)
        at_ = {"the one written": far, "the one after it": place["next"]}
        bits = [what_is(at_[x["frame"]], x["word"], x["bit"]) for x in w["c_differs"]]
        b_c = [recs[w["records"][j]]["frames"][0][place["word"]] >> place["bit"] & 1 for j in (1, 3)]
        stop_at_c = {"write": w["entry"], "record": w["records"][3], "bits_not_as_sent": w["c_differs_in_bits"], "listed": bits,
                     "the_place_is_as_sent": b_c[0] != b_c[1]}

    # ---- the run's table: the one place, and what was set down of it
    table: dict | None = None
    if place is not None:
        def outputs_of(rows: list[dict]) -> list[dict]:
            seen_: dict = {}
            for r in rows:
                for o in r["outputs_that_read_one"]:
                    seen_[(o["register"], o["output"])] = o
            return [seen_[k] for k in sorted(seen_)]

        table = {"rule": place["rule"], "cell": place["cell"], "register": place["register"], "output": place["output"],
                 "address": f"{place['address']:#010x}/{place['word']}/{place['bit']}", "inverted": place["inverted"],
                 "address_after": f"{place['next']:#010x}",
                 "other_places_of_the_cell": [f"{q['address']:#010x}/{q['word']}/{q['bit']}" + (" inverted" if q["inverted"] else "") for q in place["others"]],
                 "writes": table_writes}
        for k, s in enumerate(plan["states"]):
            if s["name"] != stc.BASE:                    # what was set down of every state after the write
                rows = [r for r in read_sets if r["state"] == k]
                table[s["name"].replace(" ", "_")] = {
                    "the_design_read_one_at": outputs_of(rows), "outputs_that_read_one": len(read_one.get(k, ())), "sets_of_readings": len(rows),
                    "bits_of_the_frames_other_than_the_base": [what_is(*x) for x in other_than_base[k][:BITS_LISTED]] if k in other_than_base else None,
                    "how_many_bits_other_than_the_base": len(other_than_base[k]) if k in other_than_base else None,
                    "as_the_base": len(rows) == 2 and not outputs_of(rows) and other_than_base.get(k) == []}
    out["table"] = table

    # ---- the status words: an edge of INIT, where the header had none before the run
    edges = [(i, what, sts) for i, what, sts in c["status_words"] if sts & J.INIT_EDGES & ~c["status_words"][0][2]]
    out["init_edges"] = [{"record": i, "where": what, "int_sts": f"{sts:08x}"} for i, what, sts in edges[:BITS_LISTED]]
    stood_before = c["status_words"][0][2] & J.INIT_EDGES
    out["init_edges_before_the_run"] = f"{stood_before:#x}"
    if stood_before:
        bad(f"INT_STS before the run ({c['status_words'][0][2]:08x}) already records an edge of INIT (bits {stood_before:#x}): the bit stays, "
            "and an edge of that kind after a write cannot be seen in it")
    if edges:
        first_edge = edges[0]
        sent_before = sum(1 for w in writes if w.get("sent") and len(w["records"]) > 2 and w["records"][2] <= first_edge[0])
        bad(f"an edge of INIT is recorded in INT_STS ({first_edge[2]:08x}, {first_edge[1]}, record {first_edge[0]}) that was not there before the run"
            + (f" — after {sent_before} write(s)" if sent_before else ""))

    # ---- bit 5, by what each record delivered: every read of the list and every reading A, B and C
    said_at: list[int] = []
    quiet_at: list[int] = []
    nothing_said_of: list[int] = []
    counted: list[dict] = []
    for rec in recs:
        if rec["kind"] != 0 or rec["n"] == J.NONE:
            continue                                      # the reference frame, a write, a read of a register (which reads no frame): of none of these anything is said
        delivered = [(rec["far"] + j, frame) for j, frame in enumerate(rec["frames"])] if rec["own"] == 0 else []
        what, counts = said_of(delivered, base)
        (said_at if what else nothing_said_of if what is None else quiet_at).append(rec["i"])
        if any(counts):
            counted.append({"record": rec["i"], "places_other_than_stored": counts, "said": "raised" if what else "nothing" if what is None else "quiet"})
    shown = out["bit_5"]["shown_after_records"]
    out["bit_5"].update(said_to_show_after_records=said_at, said_quiet_after=len(quiet_at), nothing_said_of_records=nothing_said_of,
                        records_with_a_frame_other_than_stored=counted[:BITS_LISTED],
                        shown_where_it_was_said_quiet=sorted(set(shown) - set(said_at) - set(nothing_said_of)),
                        not_shown_where_it_was_said=sorted(set(said_at) - set(shown)),
                        shown_where_nothing_was_said=sorted(set(shown) & set(nothing_said_of)),
                        as_said=bool(base) and not (set(shown) - set(said_at) - set(nothing_said_of)) and not (set(said_at) - set(shown))
                        and not out["bit_5"]["still_set_after_clearing"] and out["bit_5"]["cleared_after_records"] == shown)

    # A reading C that is not what was sent, and nothing else wrong: the header then says the stop the records imply
    # (the stage's judge has held it to them), and the run is the outcome section 49 names.
    named_stop = stop_at_c is not None and not out["problems"]
    out["run"] = {"step": STEP.get(kind), "kind": kind, "run": index, "runs": plan["runs"] if plan else None,
                  "states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole,
                  "place": table["address"] if table else None, "rule": table["rule"] if table else None,
                  "stopped_at_reading_c": stop_at_c, "a_named_outcome": named_stop,
                  "bit_5_as_said": out["bit_5"]["as_said"], "bit_5_said_of_every_record": not nothing_said_of,
                  "what_it_cannot_show": "why a place does what it does; whether the second frame of a stream is written; anything of a frame the run does "
                                         "not read, or that does not show in a read or in the design's 32 outputs (docs/s4_plan.md, section 49)"}
    if status != 1:
        code = status & 0xFF
        if named_stop:
            bad(f"the run stopped at reading C of write {stop_at_c['write']}: {stop_at_c['bits_not_as_sent']} bit(s) of the two frames are not what was sent, "
                + ("the place itself among them" if not stop_at_c["the_place_is_as_sent"] else "and the place itself is as sent")
                + " — an outcome section 49 names, and a stop: nothing was written after it, and the board is to be switched off and on")
        else:
            bad(f"the run did not complete: status {status:#x}"
                + (f" ({J.WRITE_CODES[code]})" if status & 0xF00 == 0xB00 and code in J.WRITE_CODES else
                   f" ({J.MARK_STOP})" if status == 0xB00 | J.C_W_MARK else
                   f" ({J.PL_CODES[code]})" if status & 0xF00 == 0xA00 and code in J.PL_CODES else ""))
    if anomalies and status == 1:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge_run(words: list[int], known: dict | None, planned: list[int], kind: str, index: int) -> dict:
    """Something that is no record at all — what a file that is JSON and holds `true` gives — is nothing known, and the
    verdict says what is missing."""
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: step(c, kind, index))


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[2] not in stc.KINDS or not (argv[3].isascii() and argv[3].isdigit()) or not 1 <= int(argv[3]) <= stc.RUNS:
        print(__doc__); return 2
    import s1a_run
    name = stc.set_name(argv[2], int(argv[3]))
    try:
        words = J.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    try:
        known, planned = s1a_run.known_for(name), s1a_run.planned_words(s1a_run.set_of(name))
    except (OSError, ValueError) as e:
        print(f"the run's set and what is known for it cannot be had: {e}"); return 2
    verdict = judge_run(words, known, planned, argv[2], int(argv[3]))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
