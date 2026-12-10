#!/usr/bin/env python3
"""Judge a result of a run of S4.4a or S4.4b on the host — docs/s4_plan.md, sections 49 and 50.

    s4_4_judge.py <result.bin> pass <run>      judge the result of that run of the pass; prints the verdict as JSON
    s4_4_judge.py <result.bin> four 0          the same for the run of the four

The run is one of stage 10, and everything the stage's judge holds of a result it holds of this one (host/s4_judge.py,
`judge`, used here and not changed): the sizes, the parameters echoed, the gates, every record from its raw words, the
log walked against the list, every write — the stream made again from reading B and the write list, A against B, C
against what was sent, STAT — and what all that implies for the header.

Then the step, which is this file. A run turns cells of the RAM over by writes, one after the other, reads its
frames with all of them standing, and turns them back in the opposite order (host/s4_4_states.py). Of it:

  1. **The lists and the block are the step's own** for this run of this part, made again here from the design's
     record, the census, what S2.3 and S2.4 stored and the sets of four: the addresses, the places with the masks of
     the run's cells, each cell's flip and then each again in the opposite order; three states; the list of reads.
  2. **At each write**: the bit at the place, as reading B has it, is what the cell holds before the flip; reading C
     differs from reading B in that one bit and in no other of the 202 words.
  3. **The design, from the log alone**: this judge keeps its own RAM — a cell turned over where the schedule has a
     write, which cell by the write list and S2.3's map — and holds every reading of the RAM to it. Nothing is taken
     from what the list expects. No write by user logic and no shift; the shift registers as loaded; the counter
     going on.
  4. **The frames, against what S2.2 stored**: every frame a read of the list delivered, in every state, is the frame
     the stored runs of S2.2 have for its address with the RAM all zero — but for the places of the cells that then
     stand turned over, which read the other way. The two frames of every reading A, B and C of a write are held the
     same way, with the cells that stand turned over before the write (A, B) and after it (C). This is what the pass
     is for: nothing else in what a run reads is other than it was on 2026-11-22.
  5. **The run's table**, a line a cell: its place; the bit as readings B and C have it at both of its writes; what
     the design read at the cell's address before, between and after; the records. A cell *follows* when all of it
     is as said. A run that passes has every cell of the run following.
  6. The five registers before and after, and the words the run was given for three of them; every status word, the
     two bits that record an edge of INIT among them.
  7. **Bit 5 of the status, held to what was said beforehand** (section 49): after every read that takes in a frame
     in which S2.4 found places of the shift registers — they stand as loaded in these runs; and after every read —
     of the list, or reading A, B or C of a write — that takes in a frame of the RAM whose cells standing turned over
     are fewer than four places from a pattern said quiet (host/s4_b5_states.py, `predicted_of_frame`: none
     standing and a set of four standing are quiet; one, two or three of a set are raised). After no other record.
     Where nothing is said of a frame, the verdict says of which records. **A run in which bit 5 is not as said is
     not failed for that**: the chain does not go on (host/s4_4_chain.py).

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
import s4_1_states as st  # noqa: E402
import s4_4_states as st4  # noqa: E402
import s4_b5_states as b5  # noqa: E402
import s4_judge as J  # noqa: E402
from s4_3_judge import bits_between, named, seen_from  # noqa: E402  what S4.3's judge says of a path, of two frames, and of a reading of the RAM that differs
from s4_judge import ERR_MASK, FRAME, PCFG_DONE, REC, STAGE  # noqa: E402,F401
from s1b0_judge import DATA  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402

# How many runs the pass has, and how many accesses the log of a run of each part has room for — the prober's own first,
# then every access of the run's list. Written here and not worked out from the plan when this module is loaded: the
# run script loads every judge, and a plan that cannot be made must fail what uses the plan, not everything that names
# a stage. Tests hold all three to what the plan gives for the stored map (tests/test_s4_4_host.py).
RUNS = {st4.PASS: 8, st4.FOUR: 1}
LOG_ACCESSES = {st4.PASS: 1951, st4.FOUR: 2731}
STEP = {st4.PASS: "S4.4a", st4.FOUR: "S4.4b"}
BITS_LISTED = J.BITS_LISTED
NEVER = "a run of S4.4a or S4.4b"
# The counter's step between two readings (docs/s4_plan.md, section 17, point 1, and section 54). A run of the four
# reads 72 frames between the two readings around a state, as the runs of S4.1 to S4.3 did, and is held to their bound.
# A run of the pass reads its share there — 472 to 492 frames — and the counter goes on with the frames read: run 0 of
# the pass on the board showed a step of 23,373,866 across 488 frames (evidence/s4_4a_17A6/halted_at_run00), above that
# bound, and the chain halted at it. The pass's bound is four times the other, 2^26: the step that run showed goes into
# it twice. What a bound cannot tell grows with it: a design that began again while the reading before stood within the
# bound below 2^32 — for the pass one part in 64 of the counter's range.
COUNTER_STEP_MAX = {st4.PASS: 1 << 26, st4.FOUR: J.COUNTER_STEP_MAX}
AT_MOST = "reads_a_state_at_most"                      # in what is known: fewer reads a state than the result has room for. Nothing the run script gives has it
                                                       # (s1a_run.known_for); the tests' made-up device, which is one share otherwise, has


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


SETS = {st4.set_name(kind, run): Layout(kind, run) for kind in st4.KINDS for run in range(RUNS[kind])}


def stored_by_s2_2(directory: Path) -> dict:
    """Every frame the stored runs of S2.2 have, by address: read under s2a with the RAM all zero, then all one, then
    all zero again. What is given for an address is its frame in the first of those states, which must be its frame
    in the last. From the raw words of each run. A run that is no passing run, a result that is not the board's, a
    frame read in fewer than two states or not the same in the first and the last, an address in two runs: refused."""
    frames: dict[int, list[int]] = {}
    runs = []
    for d in sorted(directory.glob("run[0-9][0-9]")):
        if not (d / "list.bin").is_file():
            continue
        rec = json.loads((d / "run.json").read_text())
        result = (d / "result.bin").read_bytes()
        if rec.get("verdict") != "PASS" or len(result) % 4 or f"{zlib.crc32(result) & 0xFFFFFFFF:08x}" != rec.get("board_crc32"):
            raise ValueError(f"a stored run of S2.2 ({named(d)}) is no passing run, or its result is not the board's")
        words = list(struct.unpack("<%dI" % (len(result) // 4), result))
        if len(words) < 8:
            raise ValueError(f"a stored result of S2.2 ({named(d)}) has no header")
        hdr, n = words[7], words[3]
        here: dict[int, list[list[int]]] = {}
        for i in range(n):
            r = words[hdr + i * REC: hdr + (i + 1) * REC]
            if len(r) == REC and r[1] == 0 and r[2] == 0 and r[15] < 0x100 and 1 <= r[14] <= 3:
                for j in range(r[14]):
                    here.setdefault(r[0] + j, []).append(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)])
        for far, seen in here.items():
            if far in frames:
                raise ValueError(f"two stored runs of S2.2 read {far:#010x}")
            if len(seen) < 2 or seen[0] != seen[-1] or len(seen[0]) != FRAME:
                raise ValueError(f"the stored run of S2.2 ({named(d)}) does not have {far:#010x} read the same in its first state and its last")
            frames[far] = seen[0]
        runs.append(named(d))
    if not frames:
        raise ValueError(f"no stored run of S2.2 in {directory}")
    return {"frames": frames, "from": runs}


def step(c: dict, kind: str, index: int) -> dict:
    """What run `index` of the part `kind` is held to beyond the stage."""
    out, known, par, log, recs, todo = c["out"], c["known"], c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, block, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["block"], c["writes"]
    bad = out["problems"].append

    # ---- 1. the lists and the block: the step's own for this run, from the design's record, the census, what S2 stored
    #         and the sets of four
    plan = None
    try:
        if known and all(k in known for k in ("registers", "census", "ram_map", "srl_map", "fours")):
            plan = st4.plan(kind, index, known, known["census"], known["ram_map"], known["srl_map"], known["fours"], known.get(AT_MOST))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
        bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if plan is None:
        if not any("the plan of the step" in p for p in out["problems"]):
            bad("the design's record, the census, what S2.3 and S2.4 stored, or the sets of four were not given: the run cannot be held to the step's plan")
    else:
        if reads != plan["reads"]:
            bad("the list of reads is not the one the step has for this run")
        if entries != [(k_, a - PL_BASE if k_ != st.A_MARK else 0, v) for k_, a, v in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this part")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != plan["wblk"]:
            bad("the write block is not the one the step has for this part: the cells' addresses, their places, each cell's flip and each again in the opposite order")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        if par[J.P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))

    # ---- the maps by place, and the sets of four
    where: dict = {}                                      # (address, word, bit) -> cell
    at: dict = {}                                         # address -> (word, bit) -> cell
    srl_frames: set = set()
    if plan is not None:
        try:
            where = J.cell_at(known["ram_map"])
            at = b5.places_of(known["ram_map"])
            srl_frames = set(st.frames_of(known["srl_map"]))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            bad(f"the maps S2.3 and S2.4 stored cannot be read by place: {type(e).__name__}: {e}")

    # ---- 3. the design from its own side: every reading again from the log, by the bits the writes turned over — which
    #         cell a bit is, by S2.3's map — and by nothing the list expects
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    ram_in_state: dict[int, list] = {}                    # what the RAM holds when the frames of a state are read
    ram_reads: list[tuple[int, int, int]] = []            # every reading of the RAM: (access, address, value)
    write_at: dict[int, int] = {}                         # entry of the write list -> the access before which its write stands
    if plan is not None:
        reg = st9.registers(known)
        loaded = st9.srl_words(known)
        ram: list[int] = [0] * st9.DEPTH                  # s2a loads its RAM with zero
        ram_addr = srl_addr = None
        stood = 0
        counter: list[int] = []
        back: list[int] = []
        # where in the log a write of the schedule stands, and where the frames of a state are read
        events: list[tuple[int, str, int]] = []
        at_ = 1
        for item in todo:
            if item[0] == "pl":
                at_ = item[2]
            elif item[0] == "read" and item[4] == 0:
                events.append((at_, "frames", item[3]))
            elif item[0] == "write":
                far, flip = block["entries"][item[1]]
                write_at[item[1]] = at_
                n_cell = where.get((far, flip >> 8, flip & 0xFF)) if flip != st.FLIP_NONE else None
                if n_cell is None:
                    bad(f"entry {item[1]} of the write list turns over " + ("no bit" if flip == st.FLIP_NONE else f"word {flip >> 8} bit {flip & 0xFF} of {far:#010x}, "
                        "which S2.3's map has as no cell of the RAM") + f": {NEVER} turns over a cell at every write")
                else:
                    events.append((at_, "turn", n_cell))
        due = 0
        turns: list[int] = []

        def come_to(k_: int) -> None:
            """Everything the schedule has before access `k_`: a bit turned over turns the cell over; the frames of a
            state are read, and what the RAM holds then is what they are held to."""
            nonlocal due
            while due < len(events) and events[due][0] <= k_:
                _, what, n_ = events[due]
                due += 1
                if what == "turn":
                    ram[n_ % st9.DEPTH] ^= 1 << n_ // st9.DEPTH
                    turns.append(n_)
                else:
                    ram_in_state[n_] = list(ram)

        for k_ in range(1, len(log)):
            word, value = log[k_]
            addr, write = word & ~3, bool(word & 1)
            come_to(k_)
            if addr == reg["RAM_ADDR"] and write:
                ram_addr = value
            elif addr == reg["SRL_ADDR"] and write:
                srl_addr = value
            elif addr == reg["RAM_DATA"] and not write:
                if ram_addr is None or ram_addr >= st9.DEPTH:
                    bad(f"PL access {k_}: the RAM read at an address ({ram_addr}) the log has not set")
                else:
                    ram_reads.append((k_, ram_addr, value))
                    if value != ram[ram_addr]:
                        bad(f"PL access {k_}: the RAM reads {value:#x} at address {ram_addr}; by the {len(turns)} write(s) of a bit before it, it holds "
                            f"{ram[ram_addr]:#x}" + seen_from(ram_addr, value, ram[ram_addr], turns[-1] if turns else None))
            elif addr == reg["SRL_DATA"] and not write:
                if srl_addr is None or srl_addr >= st9.SRL_DEPTH:
                    bad(f"PL access {k_}: the shift registers read at an address ({srl_addr}) the log has not set")
                elif value != loaded[srl_addr]:
                    bad(f"PL access {k_}: the shift registers read {value:#x} at address {srl_addr}; the design loads {loaded[srl_addr]:#x}")
            elif addr == reg["WRITES"] and not write:
                if value != 0:
                    bad(f"PL access {k_}: the design counted {value & 0xFFFF} write(s) and {value >> 16} shift(s); {NEVER} makes neither")
            elif addr == reg["COUNT"] and not write:
                if counter and value == counter[-1]:
                    stood += 1
                    bad(f"PL access {k_}: the counter read {value:#010x} twice running: the design's clock did not go on")
                elif counter and (value - counter[-1]) % 2 ** 32 > COUNTER_STEP_MAX[kind]:
                    back.append(k_)
                    bad(f"PL access {k_}: the counter read {counter[-1]:#010x} and then {value:#010x} — "
                        + ("it went back" if value < counter[-1] else f"it went on by {value - counter[-1]}, more than {COUNTER_STEP_MAX[kind]}")
                        + ": the design began again, or its clock is not the one it had" + (f" — after {len(turns)} write(s) of a bit" if turns else ""))
                counter.append(value)
            else:
                bad(f"PL access {k_}: {'a write to' if write else 'a read of'} {addr:#010x}, which no run of this step makes")
        # Where the log ends: frames the schedule reads there are held to the RAM as it then is. A write that stands
        # there is followed by no access: nothing in the log says whether it turned the cell over, and it is not
        # counted among the bits turned over (docs/s4_plan.md, section 27).
        while due < len(events) and events[due][0] <= len(log) and events[due][1] == "frames":
            ram_in_state[events[due][2]] = list(ram)
            due += 1
        pl.update(counter_readings=len(counter), counter_stood=stood, counter_not_a_step_at=back,
                  counter_first=f"{counter[0]:#010x}" if counter else None, counter_last=f"{counter[-1]:#010x}" if counter else None,
                  counter_largest_step=max(((b - a) % 2 ** 32 for a, b in zip(counter, counter[1:])), default=None),
                  ram_held=[f"{v:x}" for v in ram], readings_of_the_ram=len(ram_reads), bits_turned_over_by_writes=len(turns),
                  ram_when_the_frames_of_each_state_are_read=["".join(f"{v:x}" for v in ram_in_state[k]) for k in sorted(ram_in_state)])
        for k in sorted(ram_in_state):
            if k < len(plan["states"]) and ram_in_state[k] != plan["states"][k]["ram"]:
                differ = [a for a in range(st9.DEPTH) if ram_in_state[k][a] != plan["states"][k]["ram"][a]]
                bad(f"state {k}: by the bits the writes turned over, the RAM holds {ram_in_state[k][differ[0]]:#x} at address "
                    f"{differ[0]} when its frames are read; the step's state has {plan['states'][k]['ram'][differ[0]]:#x} there ({len(differ)} address(es) differ)")
    out["pl"] = pl

    # ---- 6. the five registers, and the words the run was given for three of them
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

    # ---- 4. the frames, against what S2.2 stored: every frame a read of the list delivered, in every state, is the
    #         frame S2.2 has for its address — but for the places of the cells the RAM then holds turned over
    stored = known.get("frames_in_s2_2") if isinstance(known, dict) else None
    s2_2: dict = stored.get("frames") if isinstance(stored, dict) and isinstance(stored.get("frames"), dict) else {}
    if not s2_2:
        bad("the frames the stored runs of S2.2 have were not given: the frames of the run cannot be held to them")

    def as_stored(far: int, ram_then: list[int]) -> list[int] | None:
        """The frame S2.2 stored for an address, with the places of the cells a RAM holds set read the other way
        (S2.2's frame is of the RAM all zero). None where S2.2 has no frame of that address, or none of 101 words."""
        base = s2_2.get(far)
        if not isinstance(base, list) or len(base) != FRAME:
            return None
        want = list(base)
        for (w, b), n_ in at.get(far, {}).items():
            if st9.cell(ram_then, n_):
                want[w] ^= 1 << b
        return want

    frames: dict = {"states_read": 0, "frames_a_state": sum(m for _, m in reads), "held_to_s2_2": 0, "differ": [], "bits_that_differ": 0, "turned_over": [],
                    "s2_2_from": stored.get("from") if isinstance(stored, dict) else None}
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames["states_read"] = len(by_state)
    # (A map that cannot be read by place is said above; no frame is then held to anything, and none is said to differ
    # for want of the cells' places — review of the as-built tree, 2026-12-09.)
    if plan is not None and s2_2 and at:
        for s in sorted(by_state):
            if s not in ram_in_state:                     # frames of a state the log does not come to: held to nothing, and said
                bad(f"state {s}: frames of it were read, and the log of the accesses does not come to where the schedule reads them")
                continue
            for far in sorted(by_state[s]):
                want = as_stored(far, ram_in_state[s])
                if want is None:
                    bad(f"state {s}: the stored runs of S2.2 have no frame of {far:#010x}, and its reading cannot be held to one")
                    continue
                frames["held_to_s2_2"] += 1
                for (w, b), n_ in sorted(at.get(far, {}).items()):
                    if st9.cell(ram_in_state[s], n_):
                        got_bit, was = by_state[s][far][w] >> b & 1, s2_2[far][w] >> b & 1
                        frames["turned_over"].append({"state": s, "frame": f"{far:#010x}", "word": w, "bit": b, "cell": n_, "reads_otherwise_than_s2_2_stored": got_bit != was})
                other = bits_between(by_state[s][far], want)
                if other:
                    frames["bits_that_differ"] += len(other)
                    if len(frames["differ"]) < BITS_LISTED:
                        frames["differ"].append({"state": s, "frame": f"{far:#010x}", "bits": len(other), "listed": [{"word": w, "bit": b} for w, b in other[:8]]})
                    bad(f"state {s}: the frame {far:#010x} is not the frame S2.2 stored for it"
                        + (", with the cells that stand turned over read the other way" if any(st9.cell(ram_in_state[s], n_) for n_ in at.get(far, {}).values()) else "")
                        + f": {len(other)} bit(s) differ")
            if s and 0 in by_state and set(by_state[s]) != set(by_state[0]):
                bad(f"state {s}: the frames read are not those state 0 read")
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")

    # ---- the two frames of a write, as its own readings have them: the frame written and the frame at the address the
    #      census has after it. Readings A and B against what S2.2 stored, with the cells that stand turned over before
    #      the write; reading C with those that stand after it. Each reading as its own transfer left it (`own`), not the
    #      code the prober gave the record: a reading C that is not what was sent has a code and is the very reading in
    #      which a frame that changed shows (review of the as-built tree of S4.3, 2026-12-06).
    next_of = {c_["address"]: c_["next"] for c_ in plan["cells"]} if plan is not None else {}
    held_readings = 0
    ram_now = [0] * st9.DEPTH
    for w in writes:
        far = int(w["address"], 16)
        second = next_of.get(far)
        n_cell = where.get((far, w["flip"]["word"], w["flip"]["bit"])) if w["flip"] is not None else None
        ram_after = list(ram_now)
        if n_cell is not None:
            ram_after[n_cell % st9.DEPTH] ^= 1 << n_cell // st9.DEPTH
        if second is not None and s2_2 and at:
            for k_, name, ram_then in zip(w["records"][:2] + w["records"][3:4], "ABC", (ram_now, ram_now, ram_after)):
                got = recs[k_]["frames"]
                if recs[k_]["own"] == 0 and len(got) == J.WS_FRAMES:
                    for j, at_far in enumerate((far, second)):
                        want = as_stored(at_far, ram_then)
                        if want is None:
                            bad(f"write {w['entry']}: the stored runs of S2.2 have no frame of {at_far:#010x}, and reading {name} cannot be held to one")
                            continue
                        held_readings += 1
                        if got[j] != want:
                            bad(f"write {w['entry']}: reading {name} of {at_far:#010x} (record {k_}) is not the frame S2.2 stored for it, with the cells that "
                                f"stand turned over {'after' if name == 'C' else 'before'} the write read the other way: {len(bits_between(got[j], want))} bit(s) differ")
        if w.get("whole"):
            ram_now = ram_after
    frames["frames_of_readings_of_writes_held_to_s2_2"] = held_readings
    out["frames"] = frames

    # ---- the writes: each the one the write list has in its place. (How many: a run that went through has the records
    #      the plan has, and the stage's judge goes on from a write only where it is whole.)
    not_the_steps: set[int] = set()
    if plan is not None:
        for w in writes:
            due_far, due_flip = plan["write_list"][w["entry"]] if w["entry"] < len(plan["write_list"]) else (None, None)
            if due_far is None or int(w["address"], 16) != due_far or w["flip"] != {"word": due_flip >> 8, "bit": due_flip & 0xFF}:
                not_the_steps.add(w["entry"])
                bad(f"write {w['entry']} is at {w['address']} and turns over {w['flip']}; the step has no such write there")

    # ---- 2. the bit at the place, as reading B has it before each write and reading C after it; and that C differs
    #         from B in that bit and in no other of the two frames
    first_of = {c_["writes"][0]: c_ for c_ in plan["cells"]} if plan is not None else {}
    second_of = {c_["writes"][1]: c_ for c_ in plan["cells"]} if plan is not None else {}
    by_entry: dict[int, dict] = {}
    for k, w in enumerate(writes):
        by_entry[w["entry"]] = said = {"records": list(w["records"]), "whole": bool(w.get("whole"))}
        if w["flip"] is None or len(w["records"]) < 2 or "b_is_a" not in w:
            continue
        if not recs[w["records"][0]]["frames"] or not recs[w["records"][1]]["frames"]:     # a record that says it read no frame: the stage's judge has said so
            continue
        word, bit = w["flip"]["word"], w["flip"]["bit"]
        b_frames = recs[w["records"][1]]["frames"]
        said["a"] = recs[w["records"][0]]["frames"][0][word] >> bit & 1
        said["b"] = out["writes"][k]["bit_at_the_place_before"] = b_frames[0][word] >> bit & 1
        cell = first_of.get(w["entry"]) or second_of.get(w["entry"])
        if cell is not None:
            due_bit = cell["bit_before"] ^ (w["entry"] in second_of)
            if said["b"] != due_bit:
                bad(f"write {w['entry']}: the bit at the place reads {said['b']} before it; by the writes before it and S2.3's map it is {due_bit}")
        if len(w["records"]) >= 4 and "c_is_what_was_sent" in w:
            c_frames = recs[w["records"][3]]["frames"]
            said["c"] = out["writes"][k]["bit_at_the_place_after"] = c_frames[0][word] >> bit & 1
            differ = [(j, wd, b_) for j in range(J.WS_FRAMES) for wd, b_ in bits_between(c_frames[j], b_frames[j])]
            out["writes"][k]["bits_in_which_c_is_not_b"] = len(differ)
            said["c_is_b_but_for_the_bit"] = differ == [(0, word, bit)]
            if not said["c_is_b_but_for_the_bit"]:
                bad(f"write {w['entry']}: reading C differs from reading B in {len(differ)} bit(s) of the two frames; it is to differ in the one bit "
                    f"turned over (word {word}, bit {bit}) and in no other")

    # ---- 5. the run's table: a line a cell
    table: list[dict] = []
    if plan is not None:
        for cell in plan["cells"]:
            a, m, inv = cell["ram_address"], cell["memory"], int(cell["inverted"])
            e1, e2 = cell["writes"]
            first, second_w = by_entry.get(e1, {}), by_entry.get(e2, {})
            p1, p2 = write_at.get(e1), write_at.get(e2)
            mine = [(k_, v >> m & 1) for k_, addr, v in ram_reads if addr == a]
            before = [v for k_, v in mine if p1 is not None and k_ < p1][-1:]
            between = [v for k_, v in mine if p1 is not None and p2 is not None and p1 <= k_ < p2]
            after = [v for k_, v in mine if p2 is not None and k_ >= p2][:1]
            holds = cell["bit_before"] ^ inv              # what the cell holds before its first write, as the design reads it
            row = {"cell": cell["cell"], "memory": m, "ram_address": a, "address": f"{cell['address']:#010x}/{cell['word']}/{cell['bit']}",
                   "address_after": f"{cell['next']:#010x}", "the_address_after_is_in_another_column": cell["column_after"] is not None,
                   "inverted": cell["inverted"], "writes": [e1, e2],
                   "bit": {"before_the_first_write": first.get("b"), "after_the_first_write": first.get("c"),
                           "before_the_second_write": [second_w.get("a"), second_w.get("b")], "after_the_second_write": second_w.get("c")},
                   "the_design_read": {"before": before[0] if before else None, "between": between, "after": after[0] if after else None},
                   "records": {"first_write": first.get("records", []), "second_write": second_w.get("records", [])}}
            row["follows"] = bool(
                first.get("whole") and second_w.get("whole") and not {e1, e2} & not_the_steps
                and first.get("b") == cell["bit_before"] and second_w.get("b") == 1 - cell["bit_before"]
                and before == [holds] and between and all(v == 1 - holds for v in between) and after == [holds])
            table.append(row)
        follow = sum(1 for row in table if row["follows"])
        if whole and follow != len(table):
            first_not = next(row for row in table if not row["follows"])
            bad(f"{follow} of the run's {len(table)} cells follow; the first that does not is cell {first_not['cell']} ({first_not['address']})")
    out["table"] = table

    # ---- 6. the status words: an edge of INIT, where the header had none before the run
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

    # ---- 7. bit 5, held to what was said beforehand: which records, by the schedule, the write list, the two maps and
    #         the sets of four
    said_at: list[int] = []
    nothing_said_of: list[int] = []
    if plan is not None and at:
        def of(fars, ram_then: list[int]) -> bool | None:
            """Whether bit 5 is said to show after a record that delivers these frames under this RAM; None where of
            one of them nothing is said and none of the others raises it."""
            raised, unsaid = bool(set(fars) & srl_frames), False
            for far in fars:
                if far in at:
                    try:
                        raised = raised or b5.predicted_of_frame(ram_then, known["fours"], at[far])["raised"]
                    except ValueError:
                        unsaid = True
            return True if raised else None if unsaid else False

        def note(i_: int, what: bool | None) -> None:
            if what is None:
                nothing_said_of.append(i_)
            elif what:
                said_at.append(i_)

        i = 1
        ram_s = [0] * st9.DEPTH                           # the RAM as the schedule has the writes
        try:
            b5.sets_of(known["fours"])                    # sets that are none: nothing is said by them, and that is not "nothing is said of a frame"
            for item in todo:
                if item[0] == "reg":
                    i += 1
                elif item[0] == "read":
                    note(i, of(range(item[1], item[1] + item[2]), ram_s))
                    i += 1
                elif item[0] == "write":
                    far, flip = block["entries"][item[1]]
                    pair = [f for f in (far, next_of.get(far)) if f is not None]
                    before = of(pair, ram_s)
                    note(i, before); note(i + 1, before)  # readings A and B
                    n_cell = where.get((far, flip >> 8, flip & 0xFF)) if flip != st.FLIP_NONE else None
                    if n_cell is not None:
                        ram_s = list(ram_s)
                        ram_s[n_cell % st9.DEPTH] ^= 1 << n_cell // st9.DEPTH
                    note(i + 3, of(pair, ram_s))          # reading C
                    i += st.WRITE_RECORDS
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            bad(f"what is said of bit 5 cannot be worked out from the sets of four: {type(e).__name__}: {e}")
            said_at, nothing_said_of = [], list(range(1, len(recs)))
    made_records = len(recs)
    due_here = [i for i in said_at if i < made_records]
    unsaid_here = [i for i in nothing_said_of if i < made_records]
    shown = out["bit_5"]["shown_after_records"]
    out["bit_5"].update(said_to_show_after_records=due_here, said_for_the_whole_run=len(said_at), nothing_said_of_records=unsaid_here,
                        shown_where_it_was_not_said=sorted(set(shown) - set(due_here) - set(unsaid_here)),
                        not_shown_where_it_was_said=sorted(set(due_here) - set(shown)),
                        as_said=plan is not None and bool(at) and not unsaid_here and sorted(shown) == due_here
                        and not out["bit_5"]["still_set_after_clearing"] and out["bit_5"]["cleared_after_records"] == shown)

    out["run"] = {"step": STEP.get(kind), "kind": kind, "run": index, "runs": plan["runs"] if plan else None,
                  "states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole,
                  "cells": [row["cell"] for row in table], "cells_that_follow": sum(1 for row in table if row["follows"]),
                  "frames_held_to_s2_2": frames["held_to_s2_2"], "bits_not_as_s2_2_stored": frames["bits_that_differ"],
                  "first_address_read": f"{reads[0][0]:#010x}" if reads else None,
                  "last_address_read": f"{reads[-1][0] + reads[-1][1] - 1:#010x}" if reads else None,
                  "bit_5_as_said": out["bit_5"]["as_said"],
                  "what_it_cannot_show": "whether the second frame of a stream is written; anything of a frame the run does not read, or that does not show "
                                         "in a read; block types 1 and 2 (docs/s4_plan.md, section 49)"}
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


def judge_run(words: list[int], known: dict | None, planned: list[int], kind: str, index: int) -> dict:
    """Something that is no record at all — what a file that is JSON and holds `true` gives — is nothing known, and the
    verdict says what is missing."""
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: step(c, kind, index))


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[2] not in st4.KINDS or not (argv[3].isascii() and argv[3].isdigit()) or int(argv[3]) >= RUNS[argv[2]]:
        print(__doc__); return 2
    import s1a_run
    name = st4.set_name(argv[2], int(argv[3]))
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
