#!/usr/bin/env python3
"""Judge a result of a run of S4.3 on the host — docs/s4_plan.md, sections 31 and 32.

    s4_3_judge.py <result.bin> up|down <run>     judge the result of that run of that part; prints the verdict as JSON

The run is one of stage 10, and everything the stage's judge holds of a result it holds of this one (host/s4_judge.py,
`judge`, used here and not changed): the sizes, the parameters echoed, the gates, every record from its raw words, the
log walked against the list, every write — the stream made again from reading B and the write list, A against B, C
against what was sent, STAT — and what all that implies for the header.

Then the step, which is this file. A run of S4.3 turns every cell of one word of one frame over by a write and back
by a second, one cell after the other (host/s4_3_states.py). Of it:

  1. **The lists and the block are the step's own** for this run of this part, made again here from the design's
     record, the census and what S2.3 and S2.4 stored: one address, one place with the mask of the word's cells, each
     cell's flip twice in the rule's order; three states; the list of reads.
  2. **At each write**: the bit at the place, as reading B has it, is what the cell holds before the flip; reading C
     differs from reading B in that one bit and in no other of the 202 words.
  3. **The design, from the log alone**: this judge keeps its own RAM — what user logic wrote, and a cell turned over
     where the schedule has a write, which cell by the write list and S2.3's map — and holds every reading of the RAM
     to it. Nothing is taken from what the list expects. The count of writes, the shift registers as loaded, the
     counter going on.
  4. **The frames**: each state against state 0, bit for bit — the places of the cells the RAM then holds otherwise
     differ, and nothing else; each state against the frames S2.3 stored for the RAM all zero — the cells the RAM then
     holds set differ, and no other bit; the two frames of every reading A against the same frames in state 0 with
     the bits the writes before it turned over.
  5. **The run's table**, a line a cell: its place; the bit as readings B and C have it at both of its writes; what
     the design read at the cell's address before, between and after; the records. A cell *follows* when all of it
     is as the rule says. A run that passes has every cell of the run following.
  6. The five registers before and after, and the words the run was given for three of them; every status word, the
     two bits that record an edge of INIT among them.
  7. **Bit 5 of the status, held to what was said beforehand** (section 31, outcome 10): it is said to show after
     every read that takes in a frame in which S2.4 found places of the shift registers, and after every read —
     of the list, or reading A, B or C of a write — that takes in a frame of which a bit then stands turned over by
     a write; and after no other record. The verdict says whether it showed after exactly those. **A run in which
     it did not is not failed for that**: the chain does not go on (host/s4_3_chain.py).
  8. **Where the address after the frame written is in another column** (the frame is the last of its column): the
     second frame of every reading A, B and C is the frame S2.2 stored for that address; that column is read in
     every state and held like every other frame.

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
import s4_3_states as st3  # noqa: E402
import s4_judge as J  # noqa: E402
from s4_judge import ERR_MASK, FRAME, PCFG_DONE, REC, STAGE  # noqa: E402,F401
from s1b0_judge import DATA  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402

# How many runs a part has, and how many accesses the log of a run of each part has room for — the prober's own first,
# then every access of the run's list. Written here and not worked out from the plan when this module is loaded: the
# run script loads every judge, and a plan that cannot be made must fail what uses the plan, not everything that names
# a stage. Tests hold all three to what the plan gives for the stored map (tests/test_s4_3_host.py).
RUNS = 8
LOG_ACCESSES = {st.UP: 13651, st.DOWN: 13779}
BITS_LISTED = J.BITS_LISTED
NEVER = "a run of S4.3"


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


SETS = {st3.set_name(kind, run): Layout(kind, run) for kind in st3.PARTS for run in range(RUNS)}


def frames_at(words: list[int], far: int) -> list[list[int]]:
    """From a stored result whose records are of the form every stage has had since S1b: each frame a clean read of
    the list delivered for an address, in the order of the records — one a state."""
    if len(words) < 8:
        raise ValueError("a stored result of fewer than eight words has no header")
    hdr, n = words[7], words[3]
    out = []
    for i in range(n):
        r = words[hdr + i * REC: hdr + (i + 1) * REC]
        if len(r) == REC and r[1] == 0 and r[2] == 0 and r[15] < 0x100 and 1 <= r[14] <= 3 and r[0] <= far < r[0] + r[14]:
            j = far - r[0]
            out.append(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)])
    return out


def named(path: Path) -> str:
    """A directory as a record names it: from the tree's root where it lies in the tree, whole where it does not."""
    return str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)


def stored_by_s2_2(directory: Path, far: int) -> dict:
    """The frame the stored runs of S2.2 have for an address: read under s2a in several states of the RAM, and the
    same in each. From the raw words of the run whose list has the address; a run that is no passing run, a result
    that is not the board's, or a frame that was not the same every time is refused."""
    for d in sorted(directory.glob("run[0-9][0-9]")):
        if not (d / "list.bin").is_file():
            continue
        raw = (d / "list.bin").read_bytes()
        if len(raw) % 4:
            raise ValueError(f"the list of reads of a stored run of S2.2 ({named(d)}) is not a whole number of words")
        reads = [(w & 0x0FFFFFFF, w >> 28) for w in struct.unpack("<%dI" % (len(raw) // 4), raw)]
        if not any(a <= far < a + n for a, n in reads):
            continue
        rec = json.loads((d / "run.json").read_text())
        result = (d / "result.bin").read_bytes()
        if rec.get("verdict") != "PASS" or len(result) % 4 or f"{zlib.crc32(result) & 0xFFFFFFFF:08x}" != rec.get("board_crc32"):
            raise ValueError(f"the stored run of S2.2 that read {far:#010x} ({named(d)}) is no passing run, or its result is not the board's")
        frames = frames_at(list(struct.unpack("<%dI" % (len(result) // 4), result)), far)
        if len(frames) < 2 or any(f != frames[0] or len(f) != FRAME for f in frames):
            raise ValueError(f"the stored run of S2.2 does not have {far:#010x} read the same in each of its states")
        return {"address": f"{far:#010x}", "words": frames[0], "states": len(frames), "from": named(d)}
    raise ValueError(f"no stored run of S2.2 in {directory} read {far:#010x}")


def seen_from(addr: int, got: int, held: int, cell: int | None) -> str:
    """Of a reading of the RAM that is not what the RAM holds: where the bits that differ lie, seen from the cell a
    write last turned over (section 31, outcome 4)."""
    if cell is None:
        return ""
    a, m = cell % st9.DEPTH, cell // st9.DEPTH
    where = sorted({"the cell itself" if (addr, k) == (a, m) else "the cell's own address in another memory" if addr == a
                    else "another address of its memory" if k == m else "neither its address nor its memory"
                    for k in range(st9.MEMORIES) if (got ^ held) >> k & 1})
    return f" — seen from cell {cell}, the last a write turned over: " + (", ".join(where) or "no bit of the four memories")


def bits_between(a: list[int], b: list[int]) -> list[tuple[int, int]]:
    return [(w, k) for w in range(min(len(a), len(b))) if a[w] != b[w] for k in range(32) if (a[w] ^ b[w]) >> k & 1]


def step(c: dict, kind: str, index: int) -> dict:
    """What run `index` of the part `kind` is held to beyond the stage."""
    out, known, par, log, recs, todo = c["out"], c["known"], c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, block, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["block"], c["writes"]
    bad = out["problems"].append

    # ---- 1. the lists and the block: the step's own for this run, from the design's record, the census and what S2 stored
    plan = None
    try:
        if known and all(k in known for k in ("registers", "census", "ram_map", "srl_map")):
            plan = st3.plan(kind, index, known, known["census"], known["ram_map"], known["srl_map"])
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
            bad("the write block is not the one the step has for this run: one address, one place with the mask of the word's cells, each cell's flip twice")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        if par[J.P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[J.P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))

    # ---- 3. the design from its own side: every reading again from the log, by what user logic wrote and the bits the
    #         writes turned over — which cell a bit is, by S2.3's map — and by nothing the list expects
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    ram_in_state: dict[int, list] = {}                    # what the RAM holds when the frames of a state are read
    ram_reads: list[tuple[int, int, int]] = []            # every reading of the RAM: (access, address, value)
    write_at: dict[int, int] = {}                         # entry of the write list -> the access before which its write stands
    where: dict = {}
    if plan is not None:
        reg = st9.registers(known)
        loaded = st9.srl_words(known)
        ram: list[int] = [0] * st9.DEPTH                  # s2a loads its RAM with zero
        ram_addr = srl_addr = None
        made = stood = 0
        counter: list[int] = []
        back: list[int] = []
        try:
            where = J.cell_at(known["ram_map"])
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            bad(f"S2.3's map of the RAM cannot be read by place: {type(e).__name__}: {e}")
        # where in the log a write of the schedule stands, and where the frames of a state are read
        events: list[tuple[int, str, int]] = []
        at = 1
        for item in todo:
            if item[0] == "pl":
                at = item[2]
            elif item[0] == "read" and item[4] == 0:
                events.append((at, "frames", item[3]))
            elif item[0] == "write":
                far, flip = block["entries"][item[1]]
                write_at[item[1]] = at
                n_cell = where.get((far, flip >> 8, flip & 0xFF)) if flip != st.FLIP_NONE else None
                if n_cell is None:
                    bad(f"entry {item[1]} of the write list turns over " + ("no bit" if flip == st.FLIP_NONE else f"word {flip >> 8} bit {flip & 0xFF} of {far:#010x}, "
                        "which S2.3's map has as no cell of the RAM") + f": {NEVER} turns over a cell at every write")
                else:
                    events.append((at, "turn", n_cell))
        due = 0
        turns: list[int] = []

        def come_to(at_: int) -> None:
            """Everything the schedule has before access `at_`: a bit turned over turns the cell over; the frames of a
            state are read, and what the RAM holds then is what they are held to."""
            nonlocal due
            while due < len(events) and events[due][0] <= at_:
                _, what, n_ = events[due]
                due += 1
                if what == "turn":
                    ram[n_ % st9.DEPTH] ^= 1 << n_ // st9.DEPTH
                    turns.append(n_)
                else:
                    ram_in_state[n_] = list(ram)

        for at in range(1, len(log)):
            word, value = log[at]
            addr, write = word & ~3, bool(word & 1)
            come_to(at)
            if addr == reg["RAM_ADDR"] and write:
                ram_addr = value
            elif addr == reg["SRL_ADDR"] and write:
                srl_addr = value
            elif addr == reg["RAM_DATA"] and write:
                if ram_addr is None or ram_addr >= st9.DEPTH or value >> st9.MEMORIES:
                    bad(f"PL access {at}: {value:#x} written to the RAM at address {ram_addr}")
                else:
                    ram[ram_addr] = value
                made += 1
                if turns:
                    bad(f"PL access {at}: user logic writes the RAM after a write of a bit: {NEVER} sets the RAM before anything is read, or not at all")
            elif addr == reg["RAM_DATA"]:
                if ram_addr is None or ram_addr >= st9.DEPTH:
                    bad(f"PL access {at}: the RAM read at an address ({ram_addr}) the log has not set")
                else:
                    ram_reads.append((at, ram_addr, value))
                    if value != ram[ram_addr]:
                        bad(f"PL access {at}: the RAM reads {value:#x} at address {ram_addr}; by what user logic wrote and the {len(turns)} write(s) of a bit "
                            f"before it, it holds {ram[ram_addr]:#x}" + seen_from(ram_addr, value, ram[ram_addr], turns[-1] if turns else None))
            elif addr == reg["SRL_DATA"] and not write:
                if srl_addr is None or srl_addr >= st9.SRL_DEPTH:
                    bad(f"PL access {at}: the shift registers read at an address ({srl_addr}) the log has not set")
                elif value != loaded[srl_addr]:
                    bad(f"PL access {at}: the shift registers read {value:#x} at address {srl_addr}; the design loads {loaded[srl_addr]:#x}")
            elif addr == reg["WRITES"] and not write:
                if value != made:
                    bad(f"PL access {at}: the design counted {value & 0xFFFF} write(s) and {value >> 16} shift(s); the log has {made} write(s) to the RAM and no shift")
            elif addr == reg["COUNT"] and not write:
                if counter and value == counter[-1]:
                    stood += 1
                    bad(f"PL access {at}: the counter read {value:#010x} twice running: the design's clock did not go on")
                elif counter and (value - counter[-1]) % 2 ** 32 > J.COUNTER_STEP_MAX:
                    back.append(at)
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {value:#010x} — "
                        + ("it went back" if value < counter[-1] else f"it went on by {value - counter[-1]}, more than {J.COUNTER_STEP_MAX}")
                        + ": the design began again, or its clock is not the one it had" + (f" — after {len(turns)} write(s) of a bit" if turns else ""))
                counter.append(value)
            else:
                bad(f"PL access {at}: {'a write to' if write else 'a read of'} {addr:#010x}, which no run of this step makes")
        # Where the log ends: frames the schedule reads there are held to the RAM as it then is. A write that stands
        # there is followed by no access: nothing in the log says whether it turned the cell over, and it is not
        # counted among the bits turned over (docs/s4_plan.md, section 27).
        while due < len(events) and events[due][0] <= len(log) and events[due][1] == "frames":
            ram_in_state[events[due][2]] = list(ram)
            due += 1
        pl.update(writes_to_the_ram_by_user_logic=made, counter_readings=len(counter), counter_stood=stood, counter_not_a_step_at=back,
                  counter_first=f"{counter[0]:#010x}" if counter else None, counter_last=f"{counter[-1]:#010x}" if counter else None,
                  counter_largest_step=max(((b - a) % 2 ** 32 for a, b in zip(counter, counter[1:])), default=None),
                  ram_held=[f"{v:x}" for v in ram], readings_of_the_ram=len(ram_reads), bits_turned_over_by_writes=len(turns),
                  ram_when_the_frames_of_each_state_are_read=["".join(f"{v:x}" for v in ram_in_state[k]) for k in sorted(ram_in_state)])
        for k in sorted(ram_in_state):
            if k < len(plan["states"]) and ram_in_state[k] != plan["states"][k]["ram"]:
                differ = [a for a in range(st9.DEPTH) if ram_in_state[k][a] != plan["states"][k]["ram"][a]]
                bad(f"state {k}: by what user logic wrote and the bits the writes turned over, the RAM holds {ram_in_state[k][differ[0]]:#x} at address "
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

    # ---- 4. the frames: every frame of the list, in every state, bit for bit against the first state's — the places of
    #         the cells the RAM holds otherwise when the frames of that state are read differ, and nothing else
    frames: dict = {"states_read": 0, "frames_a_state": sum(m for _, m in reads), "differ": [], "bits_that_differ": 0, "turned_over": []}
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames["states_read"] = len(by_state)
    turned_in: dict[int, set] = {}
    if plan is not None and 0 in ram_in_state:
        for k, ram_k in ram_in_state.items():
            turned_in[k] = {at for at, n_ in where.items() if st9.cell(ram_k, n_) != st9.cell(ram_in_state[0], n_)}
    if 0 in by_state:
        for s in sorted(by_state):
            for far in sorted(by_state[s]):
                if s == 0 or far not in by_state[0]:
                    continue
                bits = bits_between(by_state[s][far], by_state[0][far])
                want = {(w, b) for f, w, b in turned_in.get(s, ()) if f == far}
                other = [x for x in bits if x not in want]
                frames["bits_that_differ"] += len(bits)
                for w, b in sorted(want):
                    frames["turned_over"].append({"state": s, "frame": f"{far:#010x}", "word": w, "bit": b, "reads_otherwise_than_in_state_0": (w, b) in bits})
                    if (w, b) not in bits:
                        bad(f"state {s}: the bit turned over ({far:#010x}, word {w}, bit {b}) reads as it did in state 0")
                if other:
                    if len(frames["differ"]) < BITS_LISTED:
                        frames["differ"].append({"state": s, "frame": f"{far:#010x}", "bits": len(other), "listed": [{"word": w, "bit": b} for w, b in other[:8]]})
                    bad(f"state {s}: the frame {far:#010x} differs from its reading in state 0 in {len(other)} bit(s) that no write has left turned over")
            if s and set(by_state[s]) != set(by_state[0]):
                bad(f"state {s}: the frames read are not those state 0 read")
    # each state against the frames S2.3 stored for the RAM all zero: the cells the RAM then holds set, and no other bit
    base = known.get("frames_of_s2_3_state_0") if isinstance(known, dict) else None
    if not isinstance(base, dict) or not base:
        bad("the frames S2.3's code run stored for its first state were not given: the frames cannot be held to the cells the RAM holds")
    elif plan is not None:
        said_of: list[dict] = []
        try:
            for k in sorted(by_state):
                if k not in ram_in_state:                   # frames of a state the log does not come to: held to nothing, and said
                    bad(f"state {k}: frames of it were read, and the log of the accesses does not come to where the schedule reads them")
                    continue
                against = J.against_the_base({k: by_state[k]}, base, known["ram_map"], ram_in_state[k], plan["write"]["address"])
                said_of += [dict(x, cells_the_ram_holds_set=against["said"]["cells_the_state_sets"]) for x in against["said"]["states"]]
                for p in against["problems"]:
                    bad(p)
        except (ValueError, KeyError, TypeError, IndexError) as e:
            bad(f"the frames cannot be held to S2.3's map of the RAM: {type(e).__name__}: {e}")
        else:
            frames["against_s2_3_s_first_state"] = {"frames_s2_3_stored": len(base), "states": said_of}
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")

    # ---- the two frames of a write, as its own readings have them. The second is the frame at the address the census
    #      has after the one written. Reading A against the same frames in state 0, with the bits the writes before it
    #      left turned over; and (8) where that address is in another column, the second frame of A, B and C against
    #      the frame S2.2 stored for it.
    after_s2_2 = None
    if plan is not None and plan["write"]["column_after"] is not None:
        given = known.get("frame_after_in_s2_2") if isinstance(known, dict) else None
        if (not isinstance(given, dict) or given.get("address") != f"{plan['write']['next']:#010x}" or not isinstance(given.get("words"), list)
                or len(given["words"]) != FRAME):
            bad(f"the frame S2.2 stored for {plan['write']['next']:#010x}, the address after the frame written, was not given: the second frame of a write "
                "cannot be held to it")
        else:
            after_s2_2 = given["words"]
            frames["second_frame_of_a_write"] = {"address": given["address"], "held_to": given.get("from"), "readings_held": 0,
                                                 "all_zero_in_s2_2": not any(after_s2_2)}
    over: set = set()
    for w in writes:
        far = int(w["address"], 16)
        second = plan["write"]["next"] if plan is not None else None
        if after_s2_2 is not None:
            for k_, name in zip(w["records"][:2] + w["records"][3:4], "ABC"):
                got = recs[k_]["frames"]
                # The reading as its own transfer left it (`own`), not the code the prober gave the record: a reading
                # C that is not what was sent, or a reading B that is not reading A, has a code and is the very
                # reading in which a second frame that changed shows (review of the as-built tree, 2026-12-06).
                if recs[k_]["own"] == 0 and len(got) == J.WS_FRAMES:
                    frames["second_frame_of_a_write"]["readings_held"] += 1
                    if got[1] != after_s2_2:
                        bad(f"write {w['entry']}: the second frame of reading {name} (record {k_}) is not the frame S2.2 stored for {second:#010x}: "
                            f"{len(bits_between(got[1], after_s2_2))} bit(s) differ")
        if w.get("whole") and 0 in by_state and second is not None:
            a = recs[w["records"][0]]["frames"]
            for j, at_far in enumerate((far, second)):
                if at_far not in by_state[0]:
                    bad(f"write {w['entry']}: state 0 has no reading of {at_far:#010x}, and reading A cannot be held to it")
                    continue
                want_a = list(by_state[0][at_far])
                for f, wd, b_ in over:
                    if f == at_far:
                        want_a[wd] ^= 1 << b_
                if a[j] != want_a:
                    bad(f"write {w['entry']}: reading A of {at_far:#010x} is not the frame as state 0 read it"
                        + (", with the bit(s) the writes before it left turned over" if over else ""))
        if w.get("whole") and w["flip"] is not None:
            over ^= {(far, w["flip"]["word"], w["flip"]["bit"])}
    out["frames"] = frames

    # ---- the writes: as many, each the one the write list has in its place
    if plan is not None and whole:
        if len(writes) != plan["writes"] or any(not w.get("whole") for w in writes):
            bad(f"the run made {sum(1 for w in writes if w.get('whole'))} whole write(s); the step makes {plan['writes']}")
    not_the_steps: set[int] = set()
    if plan is not None:
        for w in writes:
            due_far, due_flip = plan["write_list"][w["entry"]] if w["entry"] < len(plan["write_list"]) else (None, None)
            if due_far is None or int(w["address"], 16) != due_far or w["flip"] != {"word": due_flip >> 8, "bit": due_flip & 0xFF}:
                not_the_steps.add(w["entry"])
                bad(f"write {w['entry']} is at {w['address']} and turns over {w['flip']}; the step has no such write there")

    # ---- 2. the bit at the place, as reading B has it before each write and reading C after it; and that C differs
    #         from B in that bit and in no other of the two frames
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
        if plan is not None and w["entry"] < 2 * len(plan["cells"]):
            due = plan["cells"][w["entry"] // 2]["bit_before"] ^ (w["entry"] & 1)
            if said["b"] != due:
                bad(f"write {w['entry']}: the bit at the place reads {said['b']} before it; by the part's state, the writes before it and S2.3's map it is {due}")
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
        for k, cell in enumerate(plan["cells"]):
            a, m, inv = cell["ram_address"], cell["memory"], int(cell["inverted"])
            first, second = by_entry.get(2 * k, {}), by_entry.get(2 * k + 1, {})
            p1, p2 = write_at.get(2 * k), write_at.get(2 * k + 1)
            mine = [(at_, v >> m & 1) for at_, addr, v in ram_reads if addr == a]
            before = [v for at_, v in mine if p1 is not None and at_ < p1][-1:]
            between = [v for at_, v in mine if p1 is not None and p2 is not None and p1 <= at_ < p2]
            after = [v for at_, v in mine if p2 is not None and at_ >= p2][:1]
            holds = cell["bit_before"] ^ inv              # what the cell holds before its first write, as the design reads it
            row = {"cell": cell["cell"], "memory": m, "ram_address": a, "address": f"{plan['write']['address']:#010x}/{cell['word']}/{cell['bit']}",
                   "inverted": cell["inverted"], "writes": [2 * k, 2 * k + 1],
                   "bit": {"before_the_first_write": first.get("b"), "after_the_first_write": first.get("c"),
                           "before_the_second_write": [second.get("a"), second.get("b")], "after_the_second_write": second.get("c")},
                   "the_design_read": {"before": before[0] if before else None, "between": between, "after": after[0] if after else None},
                   "records": {"first_write": first.get("records", []), "second_write": second.get("records", [])}}
            row["follows"] = bool(
                first.get("whole") and second.get("whole") and not {2 * k, 2 * k + 1} & not_the_steps
                # The bit before each write. What it was after a write is then said too: a write is whole when what
                # was sent is its reading B with the flip and its reading C is what was sent, and reading A is reading B.
                and first.get("b") == cell["bit_before"] and second.get("b") == 1 - cell["bit_before"]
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

    # ---- 7. bit 5, held to what was said beforehand: which records, by the schedule, the write list and the two maps
    said_at: list[int] = []
    try:
        srl_frames = set(st.frames_of(known["srl_map"])) if plan is not None else set()
    except (ValueError, KeyError, TypeError, AttributeError):
        srl_frames = set()
    if plan is not None:
        i = 1
        stand: set = set()                                # the bits that stand turned over, as the schedule has the writes
        second = plan["write"]["next"]
        for item in todo:
            if item[0] == "reg":
                i += 1
            elif item[0] == "read":
                taken = set(range(item[1], item[1] + item[2]))
                if taken & srl_frames or taken & {f for f, _, _ in stand}:
                    said_at.append(i)
                i += 1
            elif item[0] == "write":
                far, flip = block["entries"][item[1]]
                if {far, second} & {f for f, _, _ in stand}:
                    said_at += [i, i + 1]                 # readings A and B
                if flip != st.FLIP_NONE:
                    stand ^= {(far, flip >> 8, flip & 0xFF)}
                if {far, second} & {f for f, _, _ in stand}:
                    said_at.append(i + 3)                 # reading C
                i += st.WRITE_RECORDS
    made_records = len(recs)
    due_here = [i for i in said_at if i < made_records]
    shown = out["bit_5"]["shown_after_records"]
    out["bit_5"].update(said_to_show_after_records=due_here, said_for_the_whole_run=len(said_at),
                        shown_where_it_was_not_said=sorted(set(shown) - set(due_here)), not_shown_where_it_was_said=sorted(set(due_here) - set(shown)),
                        as_said=plan is not None and sorted(shown) == due_here and not out["bit_5"]["still_set_after_clearing"]
                        and out["bit_5"]["cleared_after_records"] == shown)

    cells = [row["cell"] for row in table]
    out["run"] = {"step": "S4.3", "kind": kind, "run": index, "states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole,
                  "address": f"{plan['write']['address']:#010x}" if plan else None, "word": plan["write"]["word"] if plan else None,
                  "address_after": f"{plan['write']['next']:#010x}" if plan else None,
                  "the_address_after_is_in_another_column": bool(plan and plan["write"]["column_after"] is not None),
                  "cells": cells, "cells_that_follow": sum(1 for row in table if row["follows"]), "bit_5_as_said": out["bit_5"]["as_said"],
                  "what_it_cannot_show": "whether the second frame of the stream is written; anything of a frame the run does not read; frames other than "
                                         "the one written and the one after it while a cell but the run's last is turned over; two bits of a frame changed "
                                         "at once (docs/s4_plan.md, section 31)"}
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
    if len(argv) != 4 or argv[2] not in st3.PARTS or not argv[3].isdigit() or st3.set_name(argv[2], int(argv[3])) not in SETS:
        print(__doc__); return 2
    import s1a_run
    name = st3.set_name(argv[2], int(argv[3]))
    try:
        words = J.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = judge_run(words, s1a_run.known_for(name), s1a_run.planned_words(s1a_run.set_of(name)), argv[2], int(argv[3]))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
