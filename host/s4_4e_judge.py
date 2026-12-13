#!/usr/bin/env python3
"""Judge a result of a run of S4.4e, round 1 or round 2, on the host — docs/s4_plan.md, sections 63, 64 and 69.

    s4_4e_judge.py <result.bin> zero <run>      judge the result of that run of part 1 — 0 to 3 of round 1, 4 to 9 of round 2; prints the verdict as JSON
    s4_4e_judge.py <result.bin> one <run>       the same for a run of part 2, which has the runs of round 1 only

The run is one of stage 10, and everything the stage's judge holds of a result it holds of this one (host/s4_judge.py,
`judge`, used here and not changed): the sizes, the parameters echoed, the gates, every record from its raw words, the
log walked against the list, every write — the stream made again from reading B and the write list, A against B, C
against what was sent, STAT — and what all that implies for the header.

Then the step, which is this file. A run shifts the part's value into the design's four shift registers 32 times, and
then turns every place of one word of one frame over by a write and back by a second, one after the other
(host/s4_4e_states.py). Held:

  1. **The lists and the block are the step's own** for this run of this part, made again here from the design's
     record, the census and what S2.3 and S2.4 stored.
  2. **The base**: every frame the first state read is the frame the stored runs of S2.4, part 1, have for its
     address with the registers at the part's value; every reading of the registers' outputs before the first write
     is that value, by the log; at each place's first write the bit at the place, as reading B has it, is what such
     a place holds over an output of that value.
  3. **The design, from the log alone**, as far as nothing is asked of it: the RAM as loaded; the count — the 32
     shifts of the base and no write by user logic; only the part's value shifted in; the counter going on.
  4. **The run ends at the base**: after the last write the frames are the stored ones and every output reads the
     part's value.
  5. The five registers before and after, the words the run was given for three of them, the edges of INIT.

**Said beforehand of every place (section 63), compared here with what the run recorded, and held by nothing:**

  * while the place is turned over, the design reads **that output otherwise than the part's value, and no other**
    of the 128;
  * after the second write every output reads the part's value again;
  * the two frames of reading C are the stored ones but for the place after the first write, and the stored ones
    after the second;
  * the frames read with the run's last place turned over are other than the stored ones at that place and at the
    other places of its cell, and nowhere else.

**A run in which a place is not as said is not failed for that**: the verdict says so (`every_place_as_said`), lists
the places, and no further run is made before the owner has read it (the chain halts).

**A stop at reading C** with nothing else wrong — a place of this round that did not take its write or did not keep
it, or another bit of the two frames that moved — is a finding and still a stop (section 63, the chain): the verdict
is FAIL with that one line, the run says `a_named_outcome`, and each bit in which reading C is not what was sent is
named by the map. The board is to be switched off and on.

**Bit 5 of the status, by what each record delivered** (section 50, point 4; section 64, point 7): for every read of
the list and every reading A, B and C, each frame is counted against the stored frame of its address for the part's
value — the places at which it is other. None in any frame: said quiet. One, two or three in some frame: said
raised. Otherwise nothing is said, and the verdict lists the record. **The second frame of readings A, B and C is at
the address the census has after the one written**, which the plan gives — not at the address one above it. A run in
which bit 5 is not as said is not failed for that; the verdict says so (`bit_5_as_said`).

**Round 2** (host/s4_4e2_states.py; sections 63 and 69) writes the places round 1 left, with a write block of the
second form: a write names bits of its two frames, and at reading C the prober sets a named bit down and does not
hold it. A run of round 2 has the shape of a run of round 1 and is held to everything above. What is said beforehand
of a place, and compared here, depends on its kind:

  * *a place round 1 left out* — one that reads as it is, with another place of its cell in the two frames: as the
    places of round 1, and **after the first write the two frames of reading C are the stored ones but for the place
    and the other places of its cell there**; at both writes reading C is other than what was sent in the bits the
    write names and in no other;
  * *an inverted place*: **at both writes reading C is reading B in every bit** — other than what was sent in the
    place and nowhere else; the design reads every output at the part's value throughout; and the frames read with
    the run's last place written are the stored ones.

A stop at reading C is then a bit that no write named and that is not what was sent.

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
import s4_4e_states as ste  # noqa: E402
import s4_4e2_states as st2  # noqa: E402
import s4_judge as J  # noqa: E402
from s4_3_judge import bits_between, named  # noqa: E402  what S4.3's judge says of a path and of two frames
from s4_4c_judge import said_of, seen_from  # noqa: E402  the rule for bit 5 by what a record delivered; an output seen from a place
from s4_judge import ERR_MASK, FRAME, PCFG_DONE, REC, STAGE  # noqa: E402,F401
from s1b0_judge import DATA  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402

# How many runs a part of round 1 has, and how many accesses the log of each has room for — the prober's own first,
# then every access of the run's list. Written here and not worked out from the plan when this module is loaded: the
# run script loads every judge, and a plan that cannot be made must fail what uses the plan, not everything that names
# a stage. A test holds both to what the plan gives for the stored map (tests/test_s4_4e_host.py).
RUNS = 4
LOG_ACCESSES = (11343, 11343, 13683, 13683)
# Round 2 (sections 63 and 69): its runs are numbered on from round 1's — the two of the places round 1 left out, then
# the four of the inverted places. Held to the plan by a test, as the numbers above are.
RUNS_2 = 6
LOG_ACCESSES_2 = (3543, 3543, 13683, 13683, 13683, 13683)
BITS_LISTED = J.BITS_LISTED
NEVER = "a run of S4.4e"
# The counter's step between two readings (docs/s4_plan.md, section 63). Between the two readings around a state a
# run reads the frames of its list: 72, or 100 where the column after is read too. The runs of S4.3 at the column's
# edge read 108 there, and on the board their largest step was 5,196,126 (evidence/s4_3_part2_17A6/run07; with 72
# frames 3,482,763 at most). Both are under the bound those runs were held to, 2^24, and so is this step held.
COUNTER_STEP_MAX = J.COUNTER_STEP_MAX


class Layout:
    """What the run script asks of the judge of a set: the layout of the run's result, and the judging of it."""

    def __init__(self, part: str, run: int) -> None:
        self.KIND, self.RUN = part, run
        self.STAGE, self.REC, self.PCFG_DONE, self.ERR_MASK = STAGE, REC, PCFG_DONE, ERR_MASK
        self.LOG_ACCESSES = (LOG_ACCESSES + LOG_ACCESSES_2)[run]
        self.HDR = 64 + 16 + 2 * self.LOG_ACCESSES
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge_run(words, known, planned, self.KIND, self.RUN)


SETS = {ste.set_name(part, run): Layout(part, run) for part in ste.PARTS for run in range(RUNS)}
SETS_2 = {ste.set_name(part, run): Layout(part, run) for part in st2.PARTS for run in range(RUNS, RUNS + RUNS_2)}     # round 2: the parts it is built for


def the_plan(part: str, index: int, known: dict) -> dict:
    """The plan of a run: round 1's for one of its four, round 2's for a run numbered on from them."""
    make = st2.plan if isinstance(index, int) and not isinstance(index, bool) and index >= RUNS else ste.plan
    return make(part, index, known, known["census"], known["ram_map"], known["srl_map"])


def stored_uniform(directory: Path) -> dict:
    """Every frame the stored runs of S2.4, part 1, have, by address and by what the registers held: read under s2a
    with the four shift registers shifted to all zero, then to all one, then to all zero again. `zero` is an
    address's frame in the first of those states, which must be its frame in the last; `one` its frame in the state
    between. From the raw words of each run. A run that is no passing run or no run of that part, a result that is
    not the board's, a frame not read in exactly three states or not the same in the first and the last, an address
    in two runs: refused."""
    zero: dict[int, list[int]] = {}
    one: dict[int, list[int]] = {}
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
            if far in zero:
                raise ValueError(f"two stored runs of S2.4, part 1, read {far:#010x}")
            if len(seen) != 3 or seen[0] != seen[2] or any(len(f) != FRAME for f in seen):
                raise ValueError(f"the stored run of S2.4, part 1 ({named(d)}) does not have {far:#010x} read in three states, the same in the first and the last")
            zero[far], one[far] = seen[0], seen[1]
        runs.append(named(d))
    if not zero:
        raise ValueError(f"no stored run of S2.4, part 1, in {directory}")
    return {ste.ZERO: zero, ste.ONE: one, "from": runs}


def step(c: dict, part: str, index: int) -> dict:
    """What run `index` of the part `part` is held to beyond the stage, and what is set down of it."""
    out, known, par, log, recs, todo = c["out"], c["known"], c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["writes"]
    bad = out["problems"].append
    rnd = st2.ROUND if isinstance(index, int) and not isinstance(index, bool) and index >= RUNS else 1   # which round the run is of, by its number

    # ---- 1. the lists and the block: the step's own for this run, from the design's record, the census and what S2 stored
    plan = None
    try:
        if known and all(k in known for k in ("registers", "census", "ram_map", "srl_map")):
            plan = the_plan(part, index, known)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
        bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if plan is None:
        if not any("the plan of the step" in p for p in out["problems"]):
            bad("the design's record, the census, or what S2.3 and S2.4 stored was not given: the run cannot be held to the step's plan")
    else:
        if reads != plan["reads"]:
            bad("the list of reads is not the one the step has for this run")
        if entries != [(k_, a - PL_BASE if k_ != st.A_MARK else 0, v) for k_, a, v in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this run of this part")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != plan["wblk"]:
            bad("the write block is not the one the step has for this run: one address, one place with the mask of the bits written, each place's flip twice"
                + (", each with the bits it names, and the places whose bits may be named" if rnd == st2.ROUND else ""))
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        if par[J.P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))
    places = plan["places"] if plan is not None else []
    value = plan["value"] if plan is not None else None
    far_w = plan["write"]["address"] if plan is not None else None
    far_after = plan["write"]["next"] if plan is not None else None
    kind = plan.get("kind") if plan is not None else None  # round 2: which kind of place the run writes; None in round 1

    # ---- S2.4's map by place: (address, word, bit) -> what the map has there
    where: dict[tuple[int, int, int], dict] = {}
    if plan is not None:
        where = {(p["address"], p["word"], p["bit"]): p for of in stc.places_of(known["srl_map"]).values() for p in of}

    def what_is(place: dict, far: int, word: int, bit: int) -> dict:
        """A bit of a frame, named by S2.4's map and seen from a place the run writes."""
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
        word_in = 2 ** st24.REGISTERS - 1 if value else 0  # what one shift of the part's value into all four is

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
            word, got = log[k_]
            addr, write = word & ~3, bool(word & 1)
            come_to(k_)
            if addr == reg["RAM_ADDR"] and write:
                ram_addr = got
            elif addr == reg["SRL_ADDR"] and write:
                srl_addr = got
            elif addr == reg["SRL_DATA"] and write:
                shifts += 1
                if got != word_in:
                    bad(f"PL access {k_}: {got:#x} shifted into the registers; this part shifts in {word_in:#x} only")
                if writes_before:
                    bad(f"PL access {k_}: the registers are shifted after a write of a place: {NEVER} shifts before anything is written, and not after")
            elif addr == reg["RAM_DATA"] and not write:
                if ram_addr is None or ram_addr >= st9.DEPTH:
                    bad(f"PL access {k_}: the RAM read at an address ({ram_addr}) the log has not set")
                elif got != st9.base()[ram_addr]:
                    bad(f"PL access {k_}: the RAM reads {got:#x} at address {ram_addr}; the design loads {st9.base()[ram_addr]:#x}, and {NEVER} writes no cell of it")
            elif addr == reg["SRL_DATA"] and not write:
                if srl_addr is None or srl_addr >= st9.SRL_DEPTH:
                    bad(f"PL access {k_}: the shift registers read at an address ({srl_addr}) the log has not set")
                else:
                    if now is None:
                        now = {"first_access": k_, "state": ended, "after_the_frames": len(frames_read) > ended, "writes_before": writes_before,
                               "shifts_before": shifts, "read": {}}
                        sets.append(now)
                    now["read"][srl_addr] = got
            elif addr == reg["WRITES"] and not write:
                if got != shifts << 16:
                    bad(f"PL access {k_}: the design counted {got & 0xFFFF} write(s) of the RAM and {got >> 16} shift(s); the log has {shifts} shift(s) before it, "
                        "and no write of the RAM")
            elif addr == reg["COUNT"] and not write:
                if counter and got == counter[-1]:
                    stood += 1
                    bad(f"PL access {k_}: the counter read {got:#010x} twice running: the design's clock did not go on")
                elif counter and (got - counter[-1]) % 2 ** 32 > COUNTER_STEP_MAX:
                    back.append(k_)
                    bad(f"PL access {k_}: the counter read {counter[-1]:#010x} and then {got:#010x} — "
                        + ("it went back" if got < counter[-1] else f"it went on by {got - counter[-1]}, more than {COUNTER_STEP_MAX}")
                        + ": the design began again, or its clock is not the one it had" + (f" — after {writes_before} write(s) of a place" if writes_before else ""))
                counter.append(got)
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

    # ---- what the design read of the registers' outputs, set by set: the part's value everywhere, or which outputs not.
    #      A set stands after as many writes as the schedule has before it: after 2k + 1, place k is turned over; after
    #      2k + 2 it is back. Before any write, and after the last, the outputs are held to the part's value (2, 4).
    by_writes: dict[int, list[list[dict]]] = {}           # writes before a set -> for each such set, the outputs that read otherwise than the part's value
    counts: dict[int, list[int]] = {}
    said_sets: list[dict] = []
    uniform = ste.the_outputs(part) if plan is not None else []
    for s in sets:
        n_w = s["writes_before"]
        place = places[(n_w - 1) // 2] if places and 0 < n_w <= 2 * len(places) else None
        other = [{"register": k, "output": a, "cell": st24.number(k, a), **({"seen_from_the_place": seen_from(place, k, a)} if place is not None else {})}
                 for a in sorted(s["read"]) for k in range(st24.REGISTERS) if (s["read"][a] ^ uniform[a]) >> k & 1]
        above = sorted(a for a, v in s["read"].items() if v >> st24.REGISTERS)
        by_writes.setdefault(n_w, []).append(other)
        counts.setdefault(n_w, []).append(len(s["read"]))
        if other or len(said_sets) < 3:                   # the first three, and every set in which an output read otherwise
            said_sets.append({"first_access": s["first_access"], "state": s["state"], "after_the_frames": s["after_the_frames"], "writes_before": n_w,
                              "outputs_read": len(s["read"]), "outputs_that_read_otherwise": other[:BITS_LISTED], "how_many_read_otherwise": len(other)})
        if above:
            bad(f"PL access {s['first_access']} on: the shift registers read a word with a bit above their four at address(es) {above[:8]}")
        if n_w == 0 and other:                            # 2. the base, by the log
            bad(f"PL access {s['first_access']} on: before any write {len(other)} output(s) of the registers read otherwise than {value} after {s['shifts_before']} "
                f"shifts of it; the first is register {other[0]['register']}, output {other[0]['output']}")
        if plan is not None and n_w == plan["writes"] and other:   # 4. the run ends at the base
            bad(f"PL access {s['first_access']} on: after the last write {len(other)} output(s) of the registers read otherwise than {value}; the first is "
                f"register {other[0]['register']}, output {other[0]['output']} ({other[0].get('seen_from_the_place')})")
    out["the_design_read"] = {"sets_of_readings": len(sets), "sets_listed": said_sets[:BITS_LISTED]}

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

    # ---- the frames, against what S2.4 stored with the registers at the part's value: the base
    stored = known.get("frames_uniform") if isinstance(known, dict) else None
    base: dict = stored.get(part) if isinstance(stored, dict) and isinstance(stored.get(part), dict) else {}
    if not base:
        bad(f"the frames the stored runs of S2.4, part 1, have with the registers all {part} were not given: the frames of the run cannot be held to them")
    frames: dict = {"states_read": 0, "frames_a_state": sum(m for _, m in reads), "against_the_base": 0, "states": [],
                    "stored_from": stored.get("from") if isinstance(stored, dict) else None}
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
            last = places[-1]
            frames["states"].append({"state": s, "name": name, "frames": len(by_state[s]), "bits_other_than_the_base": len(differ),
                                     "listed": [what_is(last, *x) for x in differ[:BITS_LISTED]]})
            if s and 0 in by_state and set(by_state[s]) != set(by_state[0]):
                bad(f"state {s}: the frames read are not those state 0 read")
            if differ and name in (ste.BASE, ste.AFTER):   # 2. the base is the stored frames; 4. and so is the end of the run
                first = what_is(last, *differ[0])
                bad(f"state {s} ({name}): {len(differ)} bit(s) of the frames are not as S2.4 stored them with the registers all {part}; the first is "
                    f"{first['frame']} word {first['word']} bit {first['bit']} ({first['what']})")
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")
    # said beforehand: with the last place turned over, the frames are other than the base at that place and at the
    # other places of its cell, and nowhere else
    turned_as_said = None
    if plan is not None and base and 1 in other_than_base:
        last = places[-1]
        want = {(last["address"], last["word"], last["bit"])} | {(q["address"], q["word"], q["bit"]) for q in last["others"]}
        if kind == st2.INVERTED:                          # said of an inverted place: it does not keep the write, and nothing is other than the base
            want = set()
        turned_as_said = set(other_than_base[1]) == want
        frames["with_the_last_place_turned_over"] = {"cell": last["cell"], "said_other_than_the_base": len(want), "other_than_the_base": len(other_than_base[1]),
                                                     "as_said": turned_as_said}
    out["frames"] = frames

    # ---- the writes: each the one the write list has in its place; the bit at the place in readings A, B and C; the
    #      two frames of reading C against the stored ones
    by_entry: dict[int, dict] = {}
    not_the_steps: set[int] = set()
    for k, w in enumerate(writes):
        due_far, due_flip = plan["write_list"][w["entry"]] if plan is not None and w["entry"] < len(plan["write_list"]) else (None, None)
        if plan is not None and (due_far is None or int(w["address"], 16) != due_far or w["flip"] != {"word": due_flip >> 8, "bit": due_flip & 0xFF}):
            not_the_steps.add(w["entry"])
            bad(f"write {w['entry']} is at {w['address']} and turns over {w['flip']}; the step has no such write there")
        by_entry[w["entry"]] = said = {"records": list(w["records"]), "whole": bool(w.get("whole"))}
        if w["flip"] is None or len(w["records"]) < 2 or "b_is_a" not in w:
            continue
        if not recs[w["records"][0]]["frames"] or not recs[w["records"][1]]["frames"]:     # a record that says it read no frame: the stage's judge has said so
            continue
        word, bit = w["flip"]["word"], w["flip"]["bit"]
        b_frames = recs[w["records"][1]]["frames"]
        said["a"] = recs[w["records"][0]]["frames"][0][word] >> bit & 1
        said["b"] = out["writes"][k]["bit_at_the_place_before"] = b_frames[0][word] >> bit & 1
        if places and w["entry"] < 2 * len(places) and not w["entry"] & 1 and said["b"] != places[w["entry"] // 2]["bit_before"]:   # 2. the base, at the place
            bad(f"write {w['entry']}: the bit at the place reads {said['b']} before it; over an output that holds {value} a place that reads "
                + ("it inverted" if places[w["entry"] // 2]["inverted"] else "as it is") + f" holds {places[w['entry'] // 2]['bit_before']}")
        if len(w["records"]) >= 4 and "c_is_what_was_sent" in w:
            c_frames = recs[w["records"][3]]["frames"]
            said["c"] = out["writes"][k]["bit_at_the_place_after"] = c_frames[0][word] >> bit & 1
            differ_c = [(j, wd, b_) for j in range(J.WS_FRAMES) for wd, b_ in bits_between(c_frames[j], b_frames[j])]
            out["writes"][k]["bits_in_which_c_is_not_b"] = len(differ_c)
            said["c_is_b_but_for_the_bit"] = differ_c == [(0, word, bit)]
            said["c_is_b"] = not differ_c
            said["c_is_what_was_sent"] = w["c_is_what_was_sent"]
            # the bits in which reading C is not what was sent, as the block counts them: over the two frames (round 2 compares them with the names)
            said["c_not_as_sent"] = sorted((J.FRAME * (x["frame"] != "the one written") + x["word"]) << 8 | x["bit"] for x in w.get("c_differs", []))
            said["c_bits_not_as_sent"] = w.get("c_differs_in_bits", 0)     # all of them: the list above holds BITS_LISTED at most
            if base and len(c_frames) == J.WS_FRAMES and all(isinstance(base.get(f), list) and len(base[f]) == FRAME for f in (far_w, far_after)):
                said["c_other_than_the_base"] = sorted((f, wd, b_) for j, f in enumerate((far_w, far_after)) for wd, b_ in bits_between(c_frames[j], base[f]))

    # ---- a stop at reading C: which bits of the two frames are not what was sent, each named by the map and seen from
    #      the place that write turns over. Whether the place itself is as sent is read off the frames: what was sent
    #      there is what reading B had, turned over.
    stop_at_c = None
    stopped = [w for w in writes if w.get("c_is_what_was_sent") is False and not w.get("c_is_what_was_sent_but_for_bits_named")]   # round 2: a bit that is named does not end a run
    if stopped and places and stopped[0]["entry"] < 2 * len(places):
        w = stopped[0]
        place = places[w["entry"] // 2]
        at_ = {"the one written": far_w, "the one after it": far_after}
        bits = [what_is(place, at_[x["frame"]], x["word"], x["bit"]) for x in w["c_differs"]]
        b_c = [recs[w["records"][j]]["frames"][0][place["word"]] >> place["bit"] & 1 for j in (1, 3)]
        stop_at_c = {"write": w["entry"], "cell": place["cell"], "record": w["records"][3], "bits_not_as_sent": w["c_differs_in_bits"], "listed": bits,
                     "the_place_is_as_sent": b_c[0] != b_c[1]}
        if kind:                                          # round 2: how many of them no name of the write has — what ended the run
            stop_at_c["bits_not_named"] = w.get("c_differs_in_bits_not_named")

    # ---- the run's table: a line a place, and whether it is as was said beforehand
    table: list[dict] = []
    for k, place in enumerate(places):
        first, second = by_entry.get(2 * k, {}), by_entry.get(2 * k + 1, {})
        over, back_ = by_writes.get(2 * k + 1, []), by_writes.get(2 * k + 2, [])
        own = (place["register"], place["output"])
        at = (place["address"], place["word"], place["bit"])
        not_as_said: list[str] = []
        asked = bool(first.get("whole") and second.get("whole") and over and back_ and not {2 * k, 2 * k + 1} & not_the_steps
                     and all(n == st9.SRL_DEPTH for n in counts.get(2 * k + 1, []) + counts.get(2 * k + 2, [])))
        if asked and kind == st2.INVERTED:                # round 2, an inverted place: said not to keep a write, and to move nothing
            for n_, w_ in (("first", first), ("second", second)):
                if not w_.get("c_is_b"):
                    not_as_said.append(f"after the {n_} write reading C is not reading B in every bit: the place, or another bit of the two frames, changed")
                if w_.get("c_other_than_the_base") != []:
                    not_as_said.append(f"after the {n_} write the two frames of reading C are not the stored ones")
            if second.get("b") != place["bit_before"]:
                not_as_said.append("before the second write the place does not read as it did before the first: it kept the write")
            if any(over):
                not_as_said.append(f"after the first write the design read {max(len(f) for f in over)} output(s) otherwise than the part's value")
            if any(back_):
                not_as_said.append(f"after the second write the design read {max(len(f) for f in back_)} output(s) otherwise than the part's value")
            not_as_said = sorted(set(not_as_said))
        elif asked:
            if second.get("b") != 1 - place["bit_before"]:
                not_as_said.append("before the second write the place reads as it did before the first: it did not keep the write")
            for found in over:
                got = {(o["register"], o["output"]) for o in found}
                if own not in got:
                    not_as_said.append("turned over, the design did not read its output otherwise than the part's value")
                if got - {own}:
                    not_as_said.append(f"turned over, the design read {len(got - {own})} other output(s) otherwise than the part's value")
            if any(back_):
                not_as_said.append(f"after the second write the design read {max(len(f) for f in back_)} output(s) otherwise than the part's value")
            # round 2, a place round 1 left out: the other places of its cell in the two frames are said to turn with it
            with_it = sorted([at] + [(q["address"], q["word"], q["bit"]) for q in place.get("names", [])])
            if first.get("c_other_than_the_base") != with_it:
                not_as_said.append("after the first write the two frames of reading C are not the stored ones but for the place"
                                   + (" and the other places of its cell there" if kind else ""))
            if second.get("c_other_than_the_base") != []:
                not_as_said.append("after the second write the two frames of reading C are not the stored ones")
            if kind and (first.get("c_not_as_sent") != list(place["named"]) or second.get("c_not_as_sent") != list(place["named"])):
                not_as_said.append("reading C is not other than what was sent in just the bits the write names, at both writes")
            not_as_said = sorted(set(not_as_said))
        table.append({"cell": place["cell"], "register": place["register"], "output": place["output"],
                      "address": f"{place['address']:#010x}/{place['word']}/{place['bit']}", "inverted": place["inverted"],
                      "other_places_of_the_cell": [f"{q['address']:#010x}/{q['word']}/{q['bit']}" + (" inverted" if q["inverted"] else "") for q in place["others"]],
                      "writes": [2 * k, 2 * k + 1],
                      **({"names": [f"{q['address']:#010x}/{q['word']}/{q['bit']}" + (" inverted" if q["inverted"] else "") for q in place["names"]],
                          "reading_c": {"is_reading_b": [first.get("c_is_b"), second.get("c_is_b")],
                                        "bits_not_as_sent": [first.get("c_bits_not_as_sent"), second.get("c_bits_not_as_sent")]}} if kind else {}),
                      "bit": {"before_the_first_write": first.get("b"), "after_the_first_write": first.get("c"),
                              "before_the_second_write": [second.get("a"), second.get("b")], "after_the_second_write": second.get("c")},
                      "the_design_read_otherwise": {"turned_over": [f[:BITS_LISTED] for f in over], "after_the_second_write": [f[:BITS_LISTED] for f in back_],
                                                    "sets_turned_over": len(over), "sets_after_the_second_write": len(back_)},
                      "records": {"first_write": first.get("records", []), "second_write": second.get("records", [])},
                      "asked": asked, "as_said": (not not_as_said) if asked else None, "not_as_said": not_as_said})
    out["table"] = table
    asked_n = sum(1 for row in table if row["asked"])
    not_said = [row["cell"] for row in table if row["asked"] and not row["as_said"]]
    every_as_said = bool(table) and asked_n == len(table) and not not_said and turned_as_said is True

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

    # ---- bit 5, by what each record delivered: every read of the list and every reading A, B and C. The frames of a
    #      read of the list are at the addresses from the record's own on; the two of a reading A, B or C are at the
    #      address written and at the address the census has after it (the plan's), which is not always the next number.
    of_a_write = {w["records"][j] for w in writes for j in (0, 1, 3) if j < len(w["records"])}
    said_at: list[int] = []
    quiet_at: list[int] = []
    nothing_said_of: list[int] = []
    counted: list[dict] = []
    for rec in recs:
        if rec["kind"] != 0 or rec["n"] == J.NONE:
            continue                                      # the reference frame, a write, a read of a register (which reads no frame): of none of these anything is said
        if rec["own"] != 0:
            delivered = []
        elif rec["i"] in of_a_write and far_after is not None:
            delivered = list(zip((rec["far"], far_after), rec["frames"]))
        else:
            delivered = [(rec["far"] + j, frame) for j, frame in enumerate(rec["frames"])]
        what, n_other = said_of(delivered, base)
        (said_at if what else nothing_said_of if what is None else quiet_at).append(rec["i"])
        if any(n_other):
            counted.append({"record": rec["i"], "places_other_than_stored": n_other, "said": "raised" if what else "nothing" if what is None else "quiet"})
    shown = out["bit_5"]["shown_after_records"]
    out["bit_5"].update(said_to_show_after_records=said_at, said_quiet_after=len(quiet_at), nothing_said_of_records=nothing_said_of,
                        records_with_a_frame_other_than_stored=counted[:BITS_LISTED], how_many_records_with_a_frame_other_than_stored=len(counted),
                        shown_where_it_was_said_quiet=sorted(set(shown) - set(said_at) - set(nothing_said_of)),
                        not_shown_where_it_was_said=sorted(set(said_at) - set(shown)),
                        shown_where_nothing_was_said=sorted(set(shown) & set(nothing_said_of)),
                        as_said=bool(base) and not (set(shown) - set(said_at) - set(nothing_said_of)) and not (set(said_at) - set(shown))
                        and not out["bit_5"]["still_set_after_clearing"] and out["bit_5"]["cleared_after_records"] == shown)

    # A reading C that is not what was sent, and nothing else wrong: the header then says the stop the records imply
    # (the stage's judge has held it to them), and the run is the finding section 63 names for this round.
    named_stop = stop_at_c is not None and not out["problems"]
    out["run"] = {"step": "S4.4e", "round": rnd, **({"kind": kind} if kind else {}), "part": part, "value": value, "run": index, "runs": plan["runs"] if plan else None,
                  "states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole,
                  "address": f"{far_w:#010x}" if plan else None, "word": plan["write"]["word"] if plan else None,
                  "address_after": f"{far_after:#010x}" if plan else None,
                  "the_address_after_is_in_another_column": bool(plan and plan["write"]["column_after"] is not None),
                  "places": [row["cell"] for row in table], "left_out": [p["cell"] for p in plan["left_out"]] if plan else None,
                  "places_asked": asked_n, "places_as_said": asked_n - len(not_said), "places_not_as_said": not_said,
                  "the_frames_with_the_last_place_turned_over_are_as_said": turned_as_said, "every_place_as_said": every_as_said,
                  "stopped_at_reading_c": stop_at_c, "a_named_outcome": named_stop,
                  "bit_5_as_said": out["bit_5"]["as_said"], "bit_5_said_of_every_record": not nothing_said_of,
                  "what_it_cannot_show": "why a place does what it does; whether the second frame of a stream is written; a place of a cell in the frame "
                                         "before the one written while any place but the run's last is turned over; anything of a frame the run does not "
                                         "read, or that does not show in a read or in the design's 32 outputs (docs/s4_plan.md, section 63)"}
    if status != 1:
        code = status & 0xFF
        if named_stop:
            bad(f"the run stopped at reading C of write {stop_at_c['write']} (cell {stop_at_c['cell']}): {stop_at_c['bits_not_as_sent']} bit(s) of the two frames "
                "are not what was sent, " + ("the place itself among them" if not stop_at_c["the_place_is_as_sent"] else "and the place itself is as sent")
                + (f"; {stop_at_c['bits_not_named']} of them the write did not name" if kind else "")
                + " — a finding section 63 names for this round, and a stop: nothing was written after it, and the board is to be switched off and on")
        else:
            bad(f"the run did not complete: status {status:#x}"
                + (f" ({J.WRITE_CODES[code]})" if status & 0xF00 == 0xB00 and code in J.WRITE_CODES else
                   f" ({J.MARK_STOP})" if status == 0xB00 | J.C_W_MARK else
                   f" ({J.PL_CODES[code]})" if status & 0xF00 == 0xA00 and code in J.PL_CODES else ""))
    if anomalies and status == 1:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge_run(words: list[int], known: dict | None, planned: list[int], part: str, index: int) -> dict:
    """Something that is no record at all — what a file that is JSON and holds `true` gives — is nothing known, and the
    verdict says what is missing."""
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: step(c, part, index))


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[2] not in ste.PARTS or not (argv[3].isascii() and argv[3].isdigit()) or ste.set_name(argv[2], int(argv[3])) not in {**SETS, **SETS_2}:
        print(__doc__); return 2
    import s1a_run
    name = ste.set_name(argv[2], int(argv[3]))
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
