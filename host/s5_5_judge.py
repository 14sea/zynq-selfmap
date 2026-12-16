#!/usr/bin/env python3
"""Judge a result of a run of S5.5 on the host — docs/s5_plan.md, sections 6 and 16.

    s5_5_judge.py <result.bin> <run>     judge the result of that run; prints the verdict as JSON

The run is one of stage 10, and everything the stage's judge holds of a result it holds of this one (host/s4_judge.py,
`judge`, used here and not changed): the sizes, the parameters echoed, the gates, every record from its raw words, the
log walked against the list, every write — the stream made again from reading B and the write list, A against B, C
against what was sent, STAT — and what all that implies for the header.

Then the step, which is this file. A run turns one cell of each memory of three or four sites of s2b over by a write
and back by a second (host/s5_5_states.py). Of it:

  1. **The lists and the block are the step's own** for this run, made again here from the design's record, the census
     and S2.5's map.
  2. **The design, from the log alone**: this judge keeps its own copy of what the 110 sites hold — what the design
     loads, and a cell turned over where the schedule has a write, which cell by the write list and S2.5's map — and
     holds to it every reading of a site and every reading of CHECK, which speaks for all 110 sites. Nothing is taken
     from what the list expects. User logic writes no cell, and the design counts none. The counter goes on.
  3. **The frames**: every frame of every state is the frame S2.5 read for its address with the design as loaded, but
     for the bits of the cells that then stand turned over. Those bits differ, and nothing else does.
  4. **At each write**: both frames of the readings A, B and C are what S2.5 read for those addresses but for the
     bits standing turned over, the bit of this write among them in C and not in A and B. The bit at the place, as
     reading B has it, is what the map and the loaded word say.
  5. **The table**: a line a cell. A cell *follows* if its two writes were whole, the bit at its place was as it must
     be before and after each, and the design read the cell as loaded in every reading before the first and after
     the second, and the opposite in every reading between.
  6. The five registers: before and after alike (the stage's judge); IDCODE and CTL0 as S3.0 read them under s2a, and
     COR1 as S4.0 did, since the prober holds a write to those words. STAT and COR0 were never read under s2b: what
     they read is set down beside what they read under s2a, and is held to nothing.
  7. Every status word, the two bits that record an edge of INIT among them.
  8. **Bit 5 of the status, held to what could be said beforehand** (below). The verdict says whether it showed after
     every record it was said for and after none it was said not to. A run in which it did not is not failed for
     that: the chain does not go on (host/s5_5_chain.py).

**What can be said of bit 5.** After a read the bit is a function of what was read (docs/s4_plan.md, section 43). What
the frames hold here is as S2.5 read them, or that with one bit turned over. From S2.5's stored runs alone:

  * the same read of the same frames as loaded: what it did then;
  * a frame as loaded: quiet, if a read that took it in with just this content was quiet; raised, if a read that took
    it in raised the bit and every other frame of that read is known quiet, or if its ones are odd in number — no
    content with an odd number was ever quiet (section 43, point 3);
  * a frame with one bit turned over: raised, if it was quiet as loaded (point 4), or if its ones are now odd in
    number; otherwise nothing is known of it.

A record is said to raise the bit if one of its frames does, to be quiet if all are, and otherwise **nothing is said**,
and the verdict lists it as that.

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
import s2_3_states as st9  # noqa: E402
import s2_5_states as s25  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_judge as J  # noqa: E402
import s5_5_states as st5  # noqa: E402
from s1b0_judge import DATA, FARBLK  # noqa: E402
from s2_judge import PL_BASE  # noqa: E402
from s4_judge import ERR_MASK, FRAME, PCFG_DONE, REC, SEU_ERR, STAGE  # noqa: E402,F401

# How many accesses the log of each run has room for. Written here and not worked out from the plan when this module is
# loaded, as in host/s4_3_judge.py; a test holds them to what the plan gives for the stored map.
LOG_ACCESSES = (24739, 24739, 15631)
LISTED = J.BITS_LISTED
LOADED_IN = s25.PART_1                                 # the stored runs of S2.5, part 1: every frame of block type 0 with s2b as loaded


class Layout:
    """What the run script asks of the judge of a set: the layout of the run's result, and the judging of it."""

    def __init__(self, run: int) -> None:
        self.KIND, self.RUN = st5.KIND, run
        self.STAGE, self.REC, self.PCFG_DONE, self.ERR_MASK = STAGE, REC, PCFG_DONE, ERR_MASK
        self.LOG_ACCESSES = LOG_ACCESSES[run]
        self.HDR = 64 + 16 + 2 * self.LOG_ACCESSES
        self.MAX_RECORDS = (J.RESULT_MAX_WORDS - self.HDR) // REC

    def judge(self, words: list[int], known: dict | None, planned: list[int]) -> dict:
        return judge_run(words, known, planned, self.RUN)


SETS = {st5.set_name(run): Layout(run) for run in range(st5.RUNS)}


def odd(frame) -> bool:
    return sum(w.bit_count() for w in frame) & 1 == 1


def as_loaded(results: list[tuple[str, list[int]]]) -> dict:
    """From the results of S2.5's part 1 — (name, words) each: every frame as the run's first state read it, the design
    as loaded; and what can be said of bit 5 after a read of it. {"frames": address -> words, "raises": address ->
    True, False or None, "reads": the addresses a read delivered -> whether it raised the bit, "from": the names}."""
    frames: dict[int, tuple] = {}
    reads: dict[tuple[int, ...], bool] = {}
    quiet: set = set()                                 # (address, content) of every frame of a read after which the bit did not show
    raised: list[list[tuple]] = []                     # the frames of every read as loaded after which it did
    for name, words in results:
        if len(words) < 8:
            raise ValueError(f"the stored result {name} has no header")
        hdr, n = words[7], words[3]
        for i in range(n):
            r = words[hdr + i * REC: hdr + (i + 1) * REC]
            if len(r) != REC or r[1] or r[2] or r[15] >= 0x100 or not 1 <= r[14] <= 3:
                continue
            got = [(r[0] + j, tuple(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)])) for j in range(r[14])]
            shows = bool(r[FARBLK + 7] & SEU_ERR)
            if not shows:
                quiet.update(got)
            if r[12]:
                continue
            for far, frame in got:
                if far in frames:
                    raise ValueError(f"two stored reads have {far:#010x} with the design as loaded")
                frames[far] = frame
            reads[tuple(far for far, _ in got)] = shows
            if shows:
                raised.append(got)
    if not frames:
        raise ValueError("no stored read of a frame with the design as loaded")
    if any(odd(frame) for _, frame in quiet):
        raise ValueError("a stored frame with an odd number of ones did not raise bit 5: what is said of the bit here does not hold")
    raises: dict[int, bool | None] = {far: False if (far, frame) in quiet else True if odd(frame) else None for far, frame in frames.items()}
    for got in raised:
        open_ = [far for far, frame in got if (far, frame) not in quiet]
        if not open_:
            raise ValueError(f"the stored read at {got[0][0]:#010x} raised bit 5, and each of its frames was read quiet: the bit is no function of what is read")
        if len(open_) == 1:
            raises[open_[0]] = True
    return {"frames": frames, "raises": raises, "reads": reads, "from": [name for name, _ in results]}


def named(path: Path) -> str:
    return str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)


@lru_cache(maxsize=2)
def stored_as_loaded(directory: Path) -> dict:
    """`as_loaded` of the stored runs of S2.5's part 1, each a passing run whose result is the board's."""
    results = []
    for d in sorted(directory.glob("run[0-9][0-9]")):
        rec, raw = json.loads((d / "run.json").read_text()), (d / "result.bin").read_bytes()
        if (rec.get("stage"), rec.get("verdict")) != ("s2_5f", "PASS") or len(raw) % 4 or f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}" != rec.get("board_crc32"):
            raise ValueError(f"the stored run {named(d)} is no passing run of S2.5's part 1, or its result is not the board's")
        results.append((named(d), list(struct.unpack("<%dI" % (len(raw) // 4), raw))))
    return as_loaded(results)


def bits_between(a, b) -> list[tuple[int, int]]:
    return [(w, k) for w in range(min(len(a), len(b))) if a[w] != b[w] for k in range(32) if (a[w] ^ b[w]) >> k & 1]


def with_bits(frame, bits) -> list[int]:
    out = list(frame)
    for w, b in bits:
        out[w] ^= 1 << b
    return out


def says_of_bit_5(loaded: dict, here: tuple[int, ...], over: set) -> bool | None:
    """Whether a read that delivers the frames at `here` raises bit 5, where the places `over` — (address, word, bit) —
    stand turned over: True, False, or None where nothing is known. A frame with bits turned over raises it where its number
    of ones is odd, and else nothing is known of it; one bit other than a frame that was read quiet is such a case, since
    as_loaded takes no quiet frame with an odd number."""
    if not any(f in here for f, _, _ in over) and here in loaded["reads"]:
        return loaded["reads"][here]
    says = []
    for f in here:
        bits = [(w, b) for f_, w, b in over if f_ == f]
        if not bits:
            says.append(loaded["raises"].get(f))
        else:
            now_odd = odd(loaded["frames"][f]) != bool(len(bits) & 1) if f in loaded["frames"] else False
            says.append(True if now_odd else None)
    return True if True in says else None if None in says else False


def alike(values: list[int]) -> dict:
    """Readings of one cell, as the table has them: how many, and the value they all have — None if they differ or
    there is none."""
    return {"readings": len(values), "value": values[0] if values and len(set(values)) == 1 else None}


def step(c: dict, index: int) -> dict:
    """What run `index` is held to beyond the stage."""
    out, known, par, log, recs, todo = c["out"], c["known"] or {}, c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, block, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["block"], c["writes"]
    bad = out["problems"].append

    # ---- 1. the lists and the block: the step's own, from the design's record, the census and S2.5's map
    plan, places, loaded_words = None, {}, []
    if not all(k in known for k in ("registers", "ram", "census", "ram_map")):
        bad("the design's record, the census, or S2.5's map was not given: the run cannot be held to the step's plan")
    else:
        try:
            plan = st5.plan(index, known, known["census"], known["ram_map"])
            loaded_words = s25.loaded(known)
            places = {(e["address"], e["word"], e["bit"]): e for e in st5.entries_of(known["ram_map"], len(loaded_words))}
        except (ValueError, KeyError, TypeError, IndexError, AttributeError, StopIteration) as e:
            plan = None
            bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    base = known.get("as_loaded_in_s2_5")
    if not isinstance(base, dict) or not base.get("frames"):
        base = None
        bad("the frames S2.5 read with the design as loaded were not given: no frame can be held to them")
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

    # ---- 2. the design from its own side: every reading again from the log
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": J.PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    write_at: dict[int, int] = {}                         # entry of the write list -> the access before which its write stands
    standing_in: dict[int, set] = {}                      # state -> the places that stand turned over when its frames are read
    cell_reads: dict[tuple[int, int], list[tuple[int, int]]] = {}      # (site, address) -> every reading of it: (access, value)
    if plan is not None:
        reg = st9.registers(known)
        hold = [list(w) for w in loaded_words]
        at, events = 1, []                                # where in the log a write stands, and where the frames of a state are read
        for item in todo:
            if item[0] == "pl":
                at = item[2]
            elif item[0] == "read" and item[4] == 0:
                events.append((at, "frames", item[3]))
            elif item[0] == "write":
                far, flip = block["entries"][item[1]]
                write_at[item[1]] = at
                events.append((at, "turn", (far, flip >> 8, flip & 0xFF)))
        over: set = set()
        site = address = None
        turns = checks = due = stood = 0
        counter: list[int] = []

        def come_to(at_: int, frames_only: bool = False) -> None:
            """Everything the schedule has before access `at_`."""
            nonlocal due, turns
            while due < len(events) and events[due][0] <= at_ and (not frames_only or events[due][1] == "frames"):
                _, what, which = events[due]
                due += 1
                if what == "frames":
                    standing_in[which] = set(over)
                elif which not in places:
                    bad(f"a write of the list turns over word {which[1]} bit {which[2]} of {which[0]:#010x}, which S2.5's map has as no cell")
                else:
                    e = places[which]
                    hold[e["site"]][e["memory"]] ^= 1 << e["ram_address"]
                    over.symmetric_difference_update({which})
                    turns += 1

        for at in range(1, len(log)):
            word, value = log[at]
            addr, write = word & ~3, bool(word & 1)
            come_to(at)
            after = f" — after {turns} write(s) of a bit" if turns else ""
            if addr == reg["SITE"]:
                if write:
                    site = value
                elif value != site:
                    bad(f"PL access {at}: the site register reads {value:#x}; {site} was written")
            elif addr == reg["RAM_ADDR"] and write:
                address = value
            elif addr in (reg["RAM_DATA"], reg["CHECK"]) and not write:
                if address is None or address >= st5.DEPTH or (addr == reg["RAM_DATA"] and (site is None or site >= len(hold))):
                    bad(f"PL access {at}: a reading of site {site} at address {address}, which the log has not set")
                elif addr == reg["CHECK"]:
                    checks += 1
                    want = s25.check_of([st5.outputs(w, address) for w in hold])
                    if value != want:
                        bad(f"PL access {at}: over all sites the design says {value:#05x} at address {address}; by what it loads and the writes before, it is {want:#05x}{after}")
                else:
                    cell_reads.setdefault((site, address), []).append((at, value))
                    want = st5.outputs(hold[site], address)
                    if value != want:
                        bad(f"PL access {at}: site {site} reads {value:#x} at address {address}; by what it loads and the writes before, it holds {want:#x}{after}")
            elif addr == reg["WRITES"] and not write:
                if value:
                    bad(f"PL access {at}: the design counted {value} write(s) by user logic; the step makes none")
            elif addr == reg["COUNT"] and not write:
                if counter and value == counter[-1]:
                    stood += 1
                    bad(f"PL access {at}: the counter read {value:#010x} twice running: the design's clock did not go on")
                elif counter and (value - counter[-1]) % 2 ** 32 > J.COUNTER_STEP_MAX:
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {value:#010x}: the design began again, or its clock is not the one it had{after}")
                counter.append(value)
            else:
                bad(f"PL access {at}: {'a write to' if write else 'a read of'} {addr:#010x}, which no run of this step makes")
        come_to(len(log), frames_only=True)               # a write that stands where the log ends is followed by no access, and is not counted
        pl.update(bits_turned_over_by_writes=turns, sites_read=sorted({s for s, _ in cell_reads}), readings_of_a_site=sum(len(v) for v in cell_reads.values()),
                  readings_over_all_sites=checks, counter_readings=len(counter), counter_stood=stood,
                  counter_first=f"{counter[0]:#010x}" if counter else None, counter_last=f"{counter[-1]:#010x}" if counter else None,
                  counter_largest_step=max(((b - a) % 2 ** 32 for a, b in zip(counter, counter[1:])), default=None),
                  turned_over_when_the_frames_are_read=[sorted(f"{f:#010x}/{w}/{b}" for f, w, b in standing_in[k]) for k in sorted(standing_in)])
        for k, stand in sorted(standing_in.items()):
            want_cells = {(x["address"], x["word"], x["bit"]) for x in (plan["cells"][n] for n in plan["states"][k]["turned_over"])} if k < len(plan["states"]) else None
            if stand != want_cells:
                bad(f"state {k}: {len(stand)} cell(s) stand turned over when its frames are read; not those the step has for the state")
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
            for got in registers[name]["values"]:
                if int(got, 16) != int(held[name], 16):
                    bad(f"{name} reads {got}; it read {held[name]} before")
        if int(in_s4_0, 16) >> 8 & 1 or any(int(got, 16) >> 8 & 1 for got in registers["COR1"]["values"]):
            bad("RBCRC_EN IS SET in COR1: the device reads itself back in the background, and no run that writes is made (docs/s4_plan.md, section 5)")
        out["registers_held_to"] = held
        out["registers_beside_s2a"] = {name: {"under_s2a": under[name], "here": sorted(registers[name]["values"]),
                                              "alike": all(int(v, 16) == int(under[name], 16) for v in registers[name]["values"])} for name in ("STAT", "COR0")}

    # ---- 3. the frames of every state: as S2.5 read them with the design as loaded, but for the bits turned over
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames: dict = {"states_read": len(by_state), "frames_a_state": sum(m for _, m in reads), "turned_over": [], "other_than_they_must_be": [], "bits_other": 0}
    if base is not None and plan is not None:
        frames["held_to"] = {"frames_s2_5_read_as_loaded": len(base["frames"]), "from": base["from"]}
        for s in sorted(by_state):
            if s not in standing_in:
                bad(f"state {s}: frames of it were read, and the log does not come to where the schedule reads them"); continue
            for far, frame in sorted(by_state[s].items()):
                if far not in base["frames"]:
                    bad(f"state {s}: S2.5 did not read {far:#010x}"); continue
                want = [(w, b) for f, w, b in standing_in[s] if f == far]
                bits = bits_between(frame, base["frames"][far])
                for w, b in sorted(want):
                    frames["turned_over"].append({"state": s, "frame": f"{far:#010x}", "word": w, "bit": b, "reads_turned_over": (w, b) in bits})
                    if (w, b) not in bits:
                        bad(f"state {s}: the bit turned over ({far:#010x}, word {w}, bit {b}) reads as it was loaded")
                other = [x for x in bits if x not in want]
                if other:
                    frames["bits_other"] += len(other)
                    if len(frames["other_than_they_must_be"]) < LISTED:
                        frames["other_than_they_must_be"].append({"state": s, "frame": f"{far:#010x}", "bits": len(other), "listed": [{"word": w, "bit": b} for w, b in other[:8]]})
                    bad(f"state {s}: the frame {far:#010x} differs in {len(other)} bit(s) from what S2.5 read with the design as loaded, and no write has left them turned over")
            if set(by_state[s]) != {far + j for far, m in reads for j in range(m)} and whole:
                bad(f"state {s}: the frames read are not those of the list")
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")

    # ---- 4. the writes: each the one the list has in its place; the two frames of its readings; the bit at the place
    by_entry: dict[int, dict] = {}
    next_of = {w["address"]: w["next"] for w in plan["write"]} if plan else {}
    over = set()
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
                got = recs[k_]["frames"]
                if recs[k_]["own"] != 0 or len(got) != J.WS_FRAMES:
                    continue
                said[name.lower()] = got[0][word] >> bit & 1
                stand = over ^ {(far, word, bit)} if name == "C" else over
                for j, f in enumerate((far, next_of[far])):
                    if base is None or f not in base["frames"]:
                        continue
                    readings_held += 1
                    differ = bits_between(got[j], with_bits(base["frames"][f], [(w_, b_) for f_, w_, b_ in stand if f_ == f]))
                    if differ:
                        bad(f"write {entry}: reading {name} (record {k_}) has {f:#010x} other than it must be in {len(differ)} bit(s), word {differ[0][0]} bit {differ[0][1]} the first: "
                            "S2.5's reading of it as loaded, with the bits that stand turned over")
            out["writes"][k].update(cell=n, turns_it="back" if back else "over", bit_at_the_place_before=said.get("b"), bit_at_the_place_after=said.get("c"))
            due_bit = plan["cells"][n]["bit_before"] ^ int(back)
            if "b" in said and said["b"] != due_bit:
                bad(f"write {entry}: the bit at the place reads {said['b']} before it; by S2.5's map, the word loaded and the writes before, it is {due_bit}")
            if "c" in said and said["c"] != 1 - due_bit:
                bad(f"write {entry}: the bit at the place reads {said['c']} after it; it was to be turned over to {1 - due_bit}")
            if w.get("whole"):
                over ^= {(far, word, bit)}
    frames["frames_of_the_writes_readings_held"] = readings_held
    out["frames"] = frames

    # ---- 5. the run's table: a line a cell
    table: list[dict] = []
    for n, cell in enumerate(plan["cells"] if plan is not None else []):
        first_e, second_e = plan["schedule"].index((n, False)), plan["schedule"].index((n, True))
        first, second = by_entry.get(first_e, {}), by_entry.get(second_e, {})
        p1, p2 = write_at.get(first_e, len(log)), write_at.get(second_e, len(log))
        mine = [(at_, v >> cell["memory"] & 1) for at_, v in cell_reads.get((cell["site"], cell["ram_address"]), [])]
        before, between, after = ([v for at_, v in mine if at_ < p1], [v for at_, v in mine if p1 <= at_ < p2], [v for at_, v in mine if at_ >= p2])
        holds, was = cell["loaded"], cell["bit_before"]
        row = {"site": cell["name"], "memory": cell["memory"], "ram_address": cell["ram_address"], "address": f"{cell['address']:#010x}/{cell['word']}/{cell['bit']}",
               "inverted": cell["inverted"], "loaded_with": holds, "writes": [first_e, second_e],
               "bit": {"before_the_first_write": first.get("b"), "after_the_first_write": first.get("c"),
                       "before_the_second_write": second.get("b"), "after_the_second_write": second.get("c")},
               "the_design_read": {"before": alike(before), "between": alike(between), "after": alike(after)},
               "records": {"first_write": first.get("records", []), "second_write": second.get("records", [])}}
        row["follows"] = bool(first.get("whole") and second.get("whole") and first["as_listed"] and second["as_listed"]
                              and [first.get("b"), first.get("c"), second.get("b"), second.get("c")] == [was, 1 - was, 1 - was, was]
                              and [alike(x)["value"] for x in (before, between, after)] == [holds, 1 - holds, holds])
        table.append(row)
    follow = sum(1 for row in table if row["follows"])
    if whole and follow != len(table):
        first_not = next(row for row in table if not row["follows"])
        bad(f"{follow} of the run's {len(table)} cells follow; the first that does not is memory {first_not['memory']} address {first_not['ram_address']} of "
            f"{first_not['site']} ({first_not['address']})")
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
    if plan is not None and base is not None:
        i, over = 1, set()
        for item in todo:
            if item[0] == "reg":
                i += 1
            elif item[0] == "read":
                said_of[i] = says_of_bit_5(base, tuple(range(item[1], item[1] + item[2])), over)
                i += 1
            elif item[0] == "write":
                far, flip = block["entries"][item[1]]
                both = (far, next_of.get(far))            # the two frames of each reading of a write
                said_of[i] = said_of[i + 1] = says_of_bit_5(base, both, over)      # readings A and B
                over ^= {(far, flip >> 8, flip & 0xFF)}
                said_of[i + 3] = says_of_bit_5(base, both, over)                   # reading C
                i += st.WRITE_RECORDS
    shown = out["bit_5"]["shown_after_records"]
    due_here = [i for i, says in sorted(said_of.items()) if says and i < len(recs)]
    nothing = [i for i, says in sorted(said_of.items()) if says is None and i < len(recs)]
    out["bit_5"].update(said_to_show_after_records=due_here, nothing_said_of_records=nothing, shown_where_nothing_was_said=sorted(set(shown) & set(nothing)),
                        shown_where_it_was_said_not_to=sorted(set(shown) - set(due_here) - set(nothing)), not_shown_where_it_was_said=sorted(set(due_here) - set(shown)))
    out["bit_5"]["as_said"] = bool(said_of) and not (out["bit_5"]["shown_where_it_was_said_not_to"] or out["bit_5"]["not_shown_where_it_was_said"]
                                                     or out["bit_5"]["still_set_after_clearing"] or out["bit_5"]["cleared_after_records"] != shown)

    out["run"] = {"step": "S5.5", "kind": st5.KIND, "run": index, "states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole,
                  "sites": list(dict.fromkeys(row["site"] for row in table)), "written": [{"address": f"{w['address']:#010x}", "address_after": f"{w['next']:#010x}",
                                                                                          "in_another_column": w["next_in_another_column"]} for w in (plan["write"] if plan else [])],
                  "cells": len(table), "cells_that_follow": follow, "bit_5_as_said": out["bit_5"]["as_said"],
                  "what_it_cannot_show": "anything of a cell of these sites that was not turned over, but that it held; anything of a frame the run does not read; "
                                         "two bits of one frame changed at once"}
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


def judge_run(words: list[int], known: dict | None, planned: list[int], index: int) -> dict:
    return J.judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: step(c, index))


def main(argv: list[str]) -> int:
    if len(argv) != 3 or not argv[2].isdigit() or int(argv[2]) >= st5.RUNS:
        print(__doc__); return 2
    import s1a_run
    name = st5.set_name(int(argv[2]))
    try:
        words = J.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = judge_run(words, s1a_run.known_for(name), s1a_run.planned_words(s1a_run.set_of(name)), int(argv[2]))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
