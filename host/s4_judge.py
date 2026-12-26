#!/usr/bin/env python3
"""Judge a result of stage 10 (S4) on the host — docs/s4_plan.md, sections 7 and 14.

    s4_judge.py <result.bin> none|loaded|set|ones|up|down     judge the result of that run of S4.0, S4.1 or S4.2; prints the verdict as JSON

The run: the host gave the prober a list of reads, a list of accesses to the probe design, and — for a run that
writes — a write block. For each state the prober made the accesses before the mark, every read of the list, and the
accesses after the mark; where a write stands among the accesses it read two frames twice, sent the first back and
the second with it, read both again, and read STAT.

The same principles as every judge here. Nothing the board reports is taken on trust: codes, order, status and counts
are derived again from the raw words; the parameters the prober echoed must be the planned ones; the gate readings are
judged; every read is held as the judge of S2.3 holds it. And of a write:

  * **The stream is made again here**, from reading B and the entry of the write list, and the stream in the record
    is held to it word for word; it is read by the host's own reading of a write (packets.write_problems), which
    knows nothing of the prober's guard. A stream that was sent and is not that is the worst thing this judge can
    find, and it says so first.
  * Reading A against reading B; reading C against what was sent; STAT against STAT before the first state; the
    three words the block of parameters names against what the registers read. Where the prober ended a run for one
    of these, the raw words must say the same; where it did not, they must not.
  * **A block of the second form** (host/s4_block2.py; docs/s4_plan.md, sections 63, 68 and 69): the one flip of a
    write may lie in the second frame where a place of the block lists it, and an entry may name up to three bits of
    the two frames. A bit of reading C that is not what was sent ends the run unless the entry names it — and where
    every such bit is named the run must have gone on. Each bit not as sent is set down with whether it was named.
    Of a block of the first form nothing is taken otherwise than before, and nothing more is set down.
  * Nothing after a stop: no record, and no access to the design.

Then the step (S4.0, S4.1): the lists are the step's own for this design; the design from its own side, by the log;
the five registers before and after; every frame read in one state against the same frame in the others, bit for
bit; the status words, the two bits that record an edge of INIT among them; bit 5 where it showed. And of the run
that sets every cell of the RAM (`ones`): its frames against the frames S2.3 stored for the RAM all zero — every cell
differs at the place S2.3's map has for it, and nothing else does; so the frame it sends back is not the frame loaded.

And of the two runs of S4.2 (`up`, `down`; docs/s4_plan.md, sections 24 and 25), which turn one bit over by a write and
turn it back by a second: the block names that one place and no other; the bit, as reading B has it before each
write, is what the cell holds then; what the design reads of the RAM is held, access by access, to what user logic
wrote **and to the bits the writes turned over, by S2.3's map** — the cell changed between the two writes and at no
other time, with no write by user logic; the frames of a state differ from the first state's in the place turned
over, while it is turned over, and in nothing else; and the frames of every state against the frames S2.3 stored for
the RAM all zero differ in the cells the RAM holds set in that state, and in no other bit.

What a run of S4.1 cannot show, and this judge does not say: that a frame was written (docs/s4_plan.md, section 14).

No database is read and nothing is graded. Nothing here is general knowledge of the device family: what a bit of a
register is called is UG470's table, and nothing is concluded from a name but where the plan says so (RBCRC_EN)."""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import packets  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
from s1a_judge import CLEANUP, CTRL_MASK, ERR_MASK, KIND, MCTRL_LPBK, PCFG_DONE, SCTLR_C, SENTINEL, _command_outcome, return_code  # noqa: E402
from s1b0_judge import DATA, DATA_WORDS, FARBLK, FRAME, MAX_READ_FRAMES, NO_OP, NONE, NOOP, POLLING, REC, describe, frames_stream, read_words  # noqa: E402
from s2_judge import COR0_FIELDS, CTL0_BITS, GATE_STATUS, PL_BASE, PL_SPAN, PLB_MAGIC, SEU_EN, SLCR_NAMES  # noqa: E402
from s2_2_judge import SEU_ERR, idle_status  # noqa: E402
from s2_3_judge import PL_BOUND, PL_CODES, load  # noqa: E402,F401

STAGE = 10
HDR0, FIXED = 64, 16                                  # the header; the PL block before its log
LIST_MAX, MAX_STATES, ACC_MAX = s2_2_shares.LIST_MAX, 80, st9.ACC_MAX
RESULT_MAX_WORDS = st.RESULT_MAX_WORDS
P_USED = 0xF7FD82BF                                   # the words of the parameter block the stage has a use for
P_WRITES, P_IDCODE, P_CTL0, P_COR1 = 20, 21, 22, 23
ID_MASK = packets.ID_MASK
REG_FAR, REG_IDCODE, REG_CTL0, REG_STAT, REG_COR0, REG_COR1 = range(6)
REG_NAME = {REG_FAR: "FAR", REG_IDCODE: "IDCODE", REG_CTL0: "CTL0", REG_STAT: "STAT", REG_COR0: "COR0", REG_COR1: "COR1"}
READ_HEADER = {REG_FAR: 0x28002001, REG_IDCODE: 0x28018001, REG_CTL0: 0x2800A001, REG_STAT: 0x2800E001, REG_COR0: 0x28012001, REG_COR1: 0x2801C001}
FIVE = (REG_IDCODE, REG_CTL0, REG_STAT, REG_COR0, REG_COR1)   # read before the first state and after the last, in this order
OP_REG, OP_WREAD = 0x200, 0x400                        # in a record's operation: a read of the register in the low bits; reading A of a write (+1 B, +2 C)
KIND_WRITE = 4
KINDS = {**KIND, KIND_WRITE: "write"}
WS_FRAMES, WS_WORDS, WS_DATA = 2, 231, 23              # a write: two frames, 231 words, the data from word 23 on
C_W_UNSTABLE, C_W_REFUSED, C_W_NOT_AS_SENT, C_W_STAT, C_W_GATE = 0x40, 0x41, 0x42, 0x43, 0x44
WRITE_CODES = {C_W_UNSTABLE: "reading B was not reading A: nothing was sent", C_W_REFUSED: "the prober refused the buffer: nothing was sent",
               C_W_NOT_AS_SENT: "reading C was not what was sent", C_W_STAT: "STAT after the write was not STAT before the first state",
               C_W_GATE: "a gate of the write did not hold: nothing was sent"}
C_W_MARK = 0x45                                        # in the header's status only: no record carries it
MARK_STOP = "a write mark was met that the check at the start had not let through: the lists changed during the run; nothing was read for it, built or sent"
GATES = {1: "IDCODE", 2: "CTL0", 3: "COR1"}
COR1_RBCRC_EN = 0x100
# configuration options register 1, as UG470's table 5-33 names its fields: (name, lowest bit, width). Reported;
# RBCRC_EN is the finding of S4.0 (docs/s4_plan.md, section 5): whether the device reads itself back in the background.
COR1_FIELDS = (("PERSIST_DEASSERT_AT_DESYNC", 17, 1), ("RBCRC_ACTION", 15, 2), ("RBCRC_NO_PIN", 9, 1), ("RBCRC_EN", 8, 1),
               ("BPI_1ST_READ_CYCLE", 2, 2), ("BPI_PAGE_SIZE", 0, 2))
STAT_NAMED = {15: "ID_ERROR", 0: "CRC_ERROR"}          # the two bits of STAT section 14 names (UG470's table of STAT)
INIT_EDGES = 0x3                                       # devcfg.INT_STS bits 1 and 0: a rising and a falling edge of INIT
# The design's counter, between one reading and the next (section 17, point 1): it must have gone on, and by no more
# than this. A counter of 32 bits passes 2^32 and reads lower afterwards — that is a step like any other; a design
# that began again reads lower too, and that is a step no run makes. The largest step between two readings in the
# stored runs of S2.3, whose list of reads S4.0 and S4.1 have, is 1,152,954 (evidence/s2_3_17A6_2026-11-23); the bound
# is fourteen times that. What it cannot tell apart is said in the plan: a counter that began again while the reading
# before stood within the bound below 2^32.
COUNTER_STEP_MAX = 1 << 24
BITS_LISTED = 64


def log_room(par: list[int]) -> int:
    """How many accesses the log has room for, as the prober's `log9` has it for this stage: the identification, and
    every entry of the list that is not a mark — the write marks are marks; 0 for counts that cannot be."""
    n, s, w = par[18], par[7], par[P_WRITES]
    return 0 if (s == 0 or s > MAX_STATES or n > ACC_MAX or w > st.MAX_WRITES or n < 2 * s + w) else 1 + n - 2 * s - w


def hdr_words(par: list[int]) -> int:
    return HDR0 + FIXED + 2 * log_room(par)


def n_records(par: list[int]) -> int:
    """The records of a run that went through."""
    return 2 + 2 * len(FIVE) + par[7] * par[16] + st.WRITE_RECORDS * par[P_WRITES]


def console_line(status: int, records: int, anomalies: int, hdr: int) -> str:
    if status == 0x500:
        return "SM%d end status=%08x" % (STAGE, status)
    return "SM%d end status=%08x records=%08x anomalies=%08x words=%08x" % (STAGE, status, records, anomalies, hdr + records * REC)


def params_valid(par: list[int]) -> bool:
    if par[P_COR1] & COR1_RBCRC_EN:                       # BRAM.15 (docs/bram_plan.md, section 51.6): the image refuses a word for COR1 with RBCRC_EN
        return False
    if par[19] & s4_block3.PL_WRITE_OTHER and par[P_WRITES]:
        par = par[:19] + [par[19] & ~s4_block3.PL_WRITE_OTHER] + par[20:]   # BRAM.15 (section 51.2): in a run that writes, the bit that lets a bit be sent other than it reads; it is no register's
    lo, hi, ref, limit, n_list = par[3], par[4], par[5], par[9], par[16]
    if (par[0], par[1], par[2]) != (0x31504D53, 1, STAGE) or lo > hi or not lo <= ref <= hi or log_room(par) == 0:
        return False
    if not 1 <= n_list <= LIST_MAX or not 0 < limit <= 0x10000000:
        return False
    if any(par[k] for k in range(32) if not P_USED >> k & 1) or par[15] & 0xFF or par[15] >> 8 not in POLLING:
        return False
    if par[19] & ~sum(1 << off for off in PL_BOUND) or par[P_IDCODE] & ~ID_MASK:
        return False
    if hdr_words(par) + n_records(par) * REC > RESULT_MAX_WORDS:
        return False
    return PL_BASE <= par[24] <= par[25] < PL_BASE + PL_SPAN


def block_of(words: list[int], par: list[int]) -> tuple[dict | None, str | None]:
    """The write block from its words, held to its form as the prober holds it: (the block, None) or (None, why it
    cannot be). A run with no write has no block, and none is looked at: its words must be none."""
    if par[P_WRITES] == 0:
        return ({"fars": [], "places": [], "entries": []}, None) if not words else (None, "a run with no write was planned with a write block")
    if len(words) >= s4_block3.WB_ENTRIES and words[0] == s4_block3.WBLK3_MAGIC:   # the third form (BRAM.15): read where it is made
        block, why = s4_block3.read(words)
        if block is not None:
            for far in block["fars"]:
                if not par[3] <= far < par[4]:
                    return None, f"the write block names {far:#010x}: it or the address after it lies outside the envelope"
            if block["other"] and not par[19] & s4_block3.PL_WRITE_OTHER:
                return None, "the write block has a place whose bits are sent other than they read, and the run's word of what it may write does not allow that"
        return block, why
    if par[19] & s4_block3.PL_WRITE_OTHER:
        return None, "the run's word of what it may write allows a bit sent other than it reads, and the write block is not of the third form"
    if len(words) >= st.WB_ENTRIES and words[0] == s4_block2.WBLK2_MAGIC:     # the second form: read where it is made
        block, why = s4_block2.read(words)
        if block is not None:
            for far in block["fars"]:
                if not par[3] <= far < par[4]:
                    return None, f"the write block names {far:#010x}: it or the address after it lies outside the envelope"
        return block, why
    if len(words) < st.WB_ENTRIES or words[0] != st.WBLK_MAGIC:
        return None, "the write block does not begin with its magic, or is cut short"
    n_fars, n_places, n_entries = words[1], words[st.WB_N_PLACES], words[st.WB_N_ENTRIES]
    if not 1 <= n_fars <= st.MAX_WRITE_FARS or n_places > st.MAX_PLACES or not 1 <= n_entries <= st.MAX_WRITES:
        return None, f"the write block counts {n_fars} addresses, {n_places} places, {n_entries} writes"
    if len(words) != st.WB_ENTRIES + 2 * n_entries:
        return None, f"the write block has {len(words)} words; with {n_entries} writes it has {st.WB_ENTRIES + 2 * n_entries}"
    fars = words[st.WB_FARS:st.WB_FARS + n_fars]
    places = [tuple(words[st.WB_PLACES + 3 * k:st.WB_PLACES + 3 * k + 3]) for k in range(n_places)]
    entries = [tuple(words[st.WB_ENTRIES + 2 * k:st.WB_ENTRIES + 2 * k + 2]) for k in range(n_entries)]
    if any(words[st.WB_FARS + n_fars:st.WB_N_PLACES]) or any(words[st.WB_PLACES + 3 * n_places:st.WB_N_ENTRIES]):
        return None, "the write block holds words where it names no address or no place"
    for far in fars:
        if not par[3] <= far < par[4]:
            return None, f"the write block names {far:#010x}: it or the address after it lies outside the envelope"
    for far, word, mask in places:
        if far not in fars or word >= FRAME:
            return None, f"the write block has a place ({far:#010x}, word {word}) that is of no address it names, or of no word of a frame"
    for far, flip in entries:
        if far not in fars:
            return None, f"the write list has a write at {far:#010x}, which the block does not name"
        if not flip_allowed(places, far, flip):
            return None, f"the write list has a flip {flip:#x} at {far:#010x} that no place of the block allows"
    return {"fars": fars, "places": places, "entries": entries}, None


def flip_allowed(places: list, far: int, flip: int) -> bool:
    if flip == st.FLIP_NONE:
        return True
    word, bit = flip >> 8, flip & 0xFF
    return word < FRAME and bit < 32 and any(p[0] == far and p[1] == word and p[2] >> bit & 1 for p in places)


def entries_of(acc: list[int]) -> list[tuple[int, int, int]]:
    return [(acc[2 * k] & 3, acc[2 * k] & ~3, acc[2 * k + 1]) for k in range(len(acc) // 2)]


def is_write_mark(kind: int, value: int) -> bool:
    return kind == st.A_MARK and value & 0xFF == st.MARK_WRITE


def entries_problems(entries: list[tuple[int, int, int]], par: list[int], block: dict) -> list[str]:
    """Why a list of accesses is not one the prober takes with this parameter block and write block — the prober's
    own check."""
    problems: list[str] = []
    state = phase = marks = 0
    for k, (kind, off, value) in enumerate(entries):
        if state >= par[7]:
            problems.append(f"entry {k}: something after the end of the last state"); break
        if is_write_mark(kind, value):
            if off or phase or marks >= par[P_WRITES] or value >> 8 >= len(block["entries"]):
                problems.append(f"entry {k}: a write mark that cannot stand there (offset {off:#x}, value {value:#x})"); break
            marks += 1
            continue
        if kind == st.A_MARK:
            if off or value != phase:
                problems.append(f"entry {k}: a mark that is not the one due (offset {off:#x}, value {value:#x})"); break
            state, phase = (state + 1, 0) if phase else (state, 1)
            continue
        if off >= PL_SPAN or not par[24] <= PL_BASE + off <= par[25]:
            problems.append(f"entry {k}: offset {off:#x} is no register of the design inside the envelope")
        elif kind == st.A_WRITE and not par[19] >> off & 1:
            problems.append(f"entry {k}: a write to offset {off:#x}, which the run may not write")
        elif kind == st.A_READ and value:
            problems.append(f"entry {k}: a reading that is only recorded has a value")
    if not problems and (state != par[7] or phase):
        problems.append(f"the list ends inside state {state}: it is not {par[7]} whole states")
    if not problems and marks != par[P_WRITES]:
        problems.append(f"the list has {marks} write mark(s); the block of parameters says {par[P_WRITES]}")
    return problems


def schedule(entries: list[tuple[int, int, int]], reads: list[tuple[int, int]], ref: int, n_states: int) -> list[tuple]:
    """What a run does, in order, from its lists: ("pl", begin, end, phase) a stretch of the log — the entries
    begin at 1, the log's first access is the prober's own —; ("reg", register, state) a register read with no
    frame; ("read", address, frames, state, k) read k of the list; ("write", entry, state); ("pass", state)."""
    todo: list[tuple] = [("pl", 0, 1, 0)] + [("reg", r, 0) for r in FIVE]
    at = begin = 1
    state = phase = 0
    for kind, _, value in entries:
        if kind != st.A_MARK:
            at += 1
            continue
        todo.append(("pl", begin, at, phase)); begin = at
        if is_write_mark(kind, value):
            todo.append(("write", value >> 8, state))
        elif value == st.MARK_FRAMES:
            todo += [("read", far, m, state, k) for k, (far, m) in enumerate(reads)]
            phase = 1
        else:
            todo.append(("pass", state)); state, phase = state + 1, 0
    return todo + [("reg", r, n_states) for r in FIVE]


def stream_of(idw: int, far: int, frames: list[list[int]], flip: int) -> list[int]:
    """The one stream a write may be (docs/s4_plan.md, section 6), made here from what the judge has: the IDCODE word,
    the address, the two frames of a reading, and the one flip — a word of the first frame; in a block of the second
    form a word of the two, so that it may be the second's (which word a flip may name is held where the block is
    read)."""
    data = list(frames[0]) + list(frames[1])
    if flip != st.FLIP_NONE:
        data[flip >> 8] ^= 1 << (flip & 0xFF)
    return ([0xFFFFFFFF] * 8 + [0xAA995566, NOOP, 0x30008001, 0x00000007, NOOP, NOOP, 0x30018001, idw, 0x30008001, 0x00000001, NOOP,
                                0x30002001, far, 0x30004000, 0x50000000 | WS_FRAMES * FRAME]
            + data + [0x30008001, 0x0000000D, NOOP, NOOP, NOOP, NOOP])


def fields(value: int, table: tuple) -> dict:
    named = sum(((1 << width) - 1) << low for _, low, width in table)
    return {"fields": {name: value >> low & (1 << width) - 1 for name, low, width in table},
            "bits_set_the_table_does_not_name": [b for b in range(31, -1, -1) if (value & ~named) >> b & 1]}


def judge(words: list[int], known: dict | None, planned: list[int], rest=None) -> dict:
    """`planned`: the 32 words of the parameter block, after them the words of the list of reads, the words of the list
    of accesses, and the words of the write block. `known`: the facts of the probe design, and under "census" the
    census. `rest`: what a step says of the run beyond what the stage is held to (step(), below)."""
    out: dict = {"problems": [], "records": []}
    bad = out["problems"].append
    planned_par = list(planned[:32])

    def invalid(why: str) -> dict:
        bad(why); out["verdict"] = "INVALID"; return out

    if len(words) < HDR0 or words[0] != 0x31524D53 or words[1] != 1:
        return invalid("not a result buffer (magic or version)")
    status, n, anomalies, total, rec_words, hdr = words[2:8]
    stop_record = words[18]
    par = words[32:64]
    HDR = hdr_words(par)
    out["header"] = {"status": f"{status:#x}", "records": n, "anomalies": anomalies, "total_words": total,
                     "ctrl": f"{words[8]:08x}", "mctrl": f"{words[9]:08x}", "int_sts_initial": f"{words[10]:08x}",
                     "status_initial": f"{words[11]:08x}", "sctlr": f"{words[12]:08x}", "cpsr": f"{words[13]:08x}",
                     "sp": f"{words[14]:08x}", "r9": f"{words[15]:08x}", "int_sts_final": f"{words[16]:08x}",
                     "status_final": f"{words[17]:08x}", "stop_record": f"{stop_record:#x}"}
    out["expected_console"] = [f"SM{STAGE} start", console_line(status, n, anomalies, HDR)]
    out["expected_return_code"] = f"{return_code(status):#x}"
    if (rec_words, hdr) != (REC, HDR) or HDR + n * REC > RESULT_MAX_WORDS or total != HDR + n * REC:
        return invalid(f"sizes do not add up for a stage-{STAGE} result: total {total}, records {n}, record size {rec_words}, header {hdr} "
                       f"(the echoed parameters give a header of {HDR})")
    if status == 0x500 and n:
        return invalid("a parameter refusal with records")
    if len(words) != total:
        return invalid(f"the buffer has {len(words)} words, the header says {total}")
    if any(words[19:32]):
        bad("reserved header words are not zero")

    lo, hi, ref, n_states, poll_limit, n_list, n_acc, n_writes = par[3], par[4], par[5], par[7], par[9], par[16], par[18], par[P_WRITES]
    out["params"] = {"far_lo": f"{lo:#010x}", "far_hi": f"{hi:#010x}", "ref_far": f"{ref:#010x}", "states": n_states,
                     "reads_in_the_list": n_list, "entries_in_the_list_of_accesses": n_acc, "may_write": f"{par[19]:#010x}", "poll_limit": poll_limit,
                     "writes": n_writes, "idcode_word": f"{par[P_IDCODE]:08x}", "ctl0_word": f"{par[P_CTL0]:08x}", "cor1_word": f"{par[P_COR1]:08x}"}
    if list(par) != planned_par:
        differ = [k for k in range(32) if k >= len(planned_par) or par[k] != planned_par[k]]
        bad(f"the parameters the prober echoed are not the planned ones (word(s) {differ}): the run did not do what was asked")

    # ---- the PL block's own form, before anything is read out of it
    plb = words[HDR0:HDR]
    room = (len(plb) - FIXED) // 2
    if plb[0] != PLB_MAGIC:
        return invalid("the PL block does not begin with its magic")
    if plb[1] > room:
        return invalid(f"the PL block counts {plb[1]} accesses, more than it has room for")
    log = [(plb[FIXED + 2 * i], plb[FIXED + 1 + 2 * i]) for i in range(plb[1])]
    if any(plb[8:FIXED]):
        bad("reserved words of the PL block are not zero")
    if any(plb[FIXED + 2 * plb[1]:]):
        bad("the PL block holds words after the last access it counts")
    if status == 0x500:
        if plb[1] or plb[2] or any(plb[4:8]) or plb[3] != 0xFFFFFFFF:
            bad("a parameter refusal, yet the PL block is not empty")
        bad("the run stopped: bad parameters"); out["verdict"] = "FAIL"; return out
    if not params_valid(par):
        return invalid(f"the echoed parameters are not a valid stage-{STAGE} parameter block")
    out["params"]["polling_loop"] = POLLING[par[15] >> 8]
    out["params"]["pl_envelope"] = [f"{par[24]:#010x}", f"{par[25]:#010x}"]

    # ---- the lists the host planned: as many words as the block says, and of the form the prober takes
    if len(planned) < 32 + n_list + 2 * n_acc:
        return invalid(f"the parameter block names {n_list} reads and {n_acc} entries; the plan has {len(planned) - 32} words after the block")
    reads = [(w & 0x0FFFFFFF, w >> 28) for w in planned[32:32 + n_list]]
    entries = entries_of(planned[32 + n_list:32 + n_list + 2 * n_acc])
    block, why = block_of(list(planned[32 + n_list + 2 * n_acc:]), par)
    if block is None:
        return invalid(f"the planned write block is not one the prober takes: {why}")
    for p in entries_problems(entries, par, block):
        return invalid(f"the planned list of accesses is not one the prober takes: {p}")
    lay = s2_2_shares.layout(known["census"]) if known and "census" in known else None
    if lay is None:
        bad("the census was not given: the list of reads and the address register cannot be held to anything")
    else:
        for p in s2_2_shares.list_problems(lay, reads):
            bad(f"the list of reads is not one made from the census: {p}")
    for k, (far, m) in enumerate(reads):
        if not 1 <= m <= MAX_READ_FRAMES or far < lo or far + m - 1 > hi:
            bad(f"read {k} of the list ({far:#010x} x{m}) is not one the prober may make in this envelope")
    out["list"] = {"reads": n_list, "frames": sum(m for _, m in reads), "first": f"{reads[0][0]:#010x}",
                   "last": f"{reads[-1][0] + reads[-1][1] - 1:#010x}"}
    out["write_block"] = {"addresses": [f"{f:#010x}" for f in block["fars"]], "places": len(block["places"]),
                          "writes": [{"address": f"{f:#010x}", "flip": None if flip == st.FLIP_NONE else {"word": flip >> 8, "bit": flip & 0xFF}}
                                     for f, flip in block["entries"]]}
    second_form = block.get("form") == 2                  # a block of the first form is none of this, and nothing more is set down of it
    third_form = block.get("form") == 3                   # BRAM.15: the second form with more places and a third kind of them
    second_form = second_form or third_form               # what is said of names below is so of both
    if second_form:
        out["write_block"].update(form=2, places_that_may_be_named=len(block["named"]),
                                  words="counted over the two frames of a stream: 0 to 100 the frame written, 101 to 201 the frame after it")
        for entry, names in zip(out["write_block"]["writes"], block["names"]):
            entry["names"] = [{"word": name >> 8, "bit": name & 0xFF} for name in names]
    if third_form:
        out["write_block"].update(form=3, places_whose_bits_are_sent_other_than_read=len(block["other"]))
        for entry, names in zip(out["write_block"]["writes"], block["sent_other"]):
            entry["sent_other_than_read"] = [{"word": name >> 8, "bit": name & 0xFF} for name in names]

    # ---- the gates
    ctrl, mctrl, sts0, sctlr, sts1 = words[8], words[9], words[10], words[12], words[16]
    failing = (0x101 if (ctrl & CTRL_MASK) != CTRL_MASK else 0x105 if ctrl & SEU_EN else 0x102 if mctrl & MCTRL_LPBK
               else 0x103 if not sts0 & PCFG_DONE else 0x104 if sctlr & SCTLR_C else 0)
    out["slcr"] = {name: {"read": f"{plb[4 + k]:08x}", "wanted": f"{par[28 + k]:08x}"} for k, name in enumerate(SLCR_NAMES)}
    if not failing:
        failing = next((0x110 | k for k in range(4) if plb[4 + k] != par[28 + k]), 0)
    elif any(plb[4:8]):
        bad("SLCR words are recorded although a gate before them fails")
    if status in GATE_STATUS:
        if n:
            bad("a gate stop with records")
        if plb[1] or plb[2] or plb[3] != 0xFFFFFFFF:
            bad("a gate stop, yet the PL block shows an access to the design")
        if failing != status:
            bad(f"the run reports a stop at the {GATE_STATUS[status]}, but the readings in its header "
                + (f"fail the {GATE_STATUS[failing]}" if failing else "satisfy every gate"))
        bad(f"the run stopped at the {GATE_STATUS[status]}"); out["verdict"] = "FAIL"; return out
    if failing:
        bad(f"the readings in the header fail the {GATE_STATUS[failing]}, yet the run went on")
    if status == 1 and (not sts1 & PCFG_DONE or sts1 & ERR_MASK):
        bad(f"the run reports done, but its final INT_STS {sts1:08x} has PCFG_DONE clear or an error bit set")

    # ---- the records, each from its raw words
    recs: list[dict] = []
    seen: dict[int, dict[int, list[int]]] = {r: {} for r in FIVE}     # register -> value -> the records it was read in, cleanly
    bit5: dict = {"shown_after_records": [], "cleared_after_records": [], "still_set_after_clearing": []}
    status_words: list[tuple[int, str, int]] = [(-1, "the header, before the run", sts0)]
    for i in range(n):
        r = words[HDR + i * REC: HDR + (i + 1) * REC]
        fb = r[FARBLK:FARBLK + 8]
        far, kind, code, m, op = r[0], r[1], r[2], r[14], r[15]
        rec = {"i": i, "far": far, "kind": kind, "code": code, "n": m, "op": op, "repeat": r[12], "ref_equal": r[10], "value": fb[4],
               "guard": r[13], "frames": [], "own": None}
        recs.append(rec)
        after = fb[7]
        if kind == KIND_WRITE:
            # ---- the record of a write: the stream as it stood in the buffer, one transfer, the status after it
            rec["stream"] = r[DATA:DATA + WS_WORDS]
            rec["flip"] = fb[4]
            if m != WS_FRAMES:
                bad(f"record {i}: a write of {m} frames")
            if any(r[16:FARBLK]) or any(fb[k] for k in (0, 1, 2, 3, 5, 6)) or any(r[DATA + WS_WORDS:]) or any(r[5:10]):
                bad(f"record {i}: a write's record holds words where a write has none")
            sent = bool(r[4])                              # the transfer was queued: it was polled at least once
            own = 0
            if sent:
                own = _command_outcome(r[3], r[4], poll_limit)
                if own < 0:
                    bad(f"record {i}: the write's transfer has status {r[3]:08x} after {r[4]} poll(s): neither done, failed nor timed out")
                    own = 0xFF
                if r[4] > poll_limit:
                    bad(f"record {i}: {r[4]} polls, above the limit {poll_limit}")
            elif not r[13]:                                # no gate and no refusal, and never queued: the status that stood before it, whatever it read
                own = _command_outcome(r[3], 0, poll_limit)
                if own < 0:
                    bad(f"record {i}: a write that was neither refused nor sent: the status before it ({r[3]:08x}) kept no transfer from being queued")
                    own = 0xFF
                if own == 0x20 and r[3] & ERR_MASK:
                    own = 0x24
            if not sent and r[13] and r[3]:
                bad(f"record {i}: a status of a transfer ({r[3]:08x}) in a write that was refused, or that a gate stopped")
            cleared = r[10]
            if cleared != 0xFFFFFFFF:
                if not after & SEU_ERR:
                    bad(f"record {i}: a clearing of bit 5 is recorded ({cleared:08x}) although the status after the write ({after:08x}) does not show it")
                elif own or idle_status(after):
                    bad(f"record {i}: bit 5 was cleared ({cleared:08x}) after a write that was not clean (status after it {after:08x})")
            rec.update(sent=sent, own=own or (idle_status(after) if sent else 0) or (idle_status(cleared) if sent and cleared != 0xFFFFFFFF else 0),
                       after=after, cleared=cleared)
            # every word of INT_STS the record has, sent or not: a word never read is zero and shows no edge
            status_words += ([(i, "the write's transfer" if sent else "before a write that was not sent", r[3]), (i, "after the write" if sent else "after a write that was not sent", after)]
                             + ([(i, "after bit 5 was cleared", cleared)] if cleared != 0xFFFFFFFF else []))
            if after & SEU_ERR:
                bit5["shown_after_records"].append(i)
                if cleared != 0xFFFFFFFF:
                    bit5["cleared_after_records"].append(i)
                    if cleared & SEU_ERR:
                        bit5["still_set_after_clearing"].append(i)
                elif sent and rec["own"] == 0:
                    bad(f"record {i}: bit 5 shows in the status after the write ({after:08x}), and nothing is recorded of its clearing")
            entry = {"index": i, "far": f"{far:#010x}", "kind": "write", "entry_of_the_write_list": op, "state": r[12], "code": f"{code:#x}",
                     "guard_word": f"{r[13]:#x}", "sent": sent, "int_sts": f"{r[3]:08x}", "polls": r[4], "int_sts_after": f"{after:08x}",
                     "stream_sha256": hashlib.sha256(b"".join(struct.pack(">I", w) for w in rec["stream"])).hexdigest()}
            if cleared != 0xFFFFFFFF:
                entry["int_sts_after_clearing_bit_5"] = f"{cleared:08x}"
            out["records"].append(entry)
            continue
        is_reg = kind == 0 and bool(op & OP_REG)
        of_list = kind == 0 and not is_reg               # a read of the list, or a reading of a write: bit 5 is cleared after it
        reg = op & 0xF if is_reg else REG_FAR
        if is_reg and (reg not in FIVE or op & ~(OP_REG | 0xF)):
            bad(f"record {i}: a register read whose operation is {op:#x}"); reg = REG_FAR
        if not (m == NONE or 1 <= m <= MAX_READ_FRAMES):
            bad(f"record {i}: {m} frames per read"); m = 1
        delivered = 0 if m == NONE else m
        nwords = read_words(m)
        data, tail = r[DATA:DATA + nwords], r[DATA + nwords:]
        rec["frames"] = [data[FRAME * (j + 1):FRAME * (j + 2)] for j in range(delivered)]
        if far < lo or far > hi or far + max(delivered, 1) - 1 > hi:
            bad(f"record {i}: reads {far:#010x} + {delivered} frame(s), outside the envelope")
        if r[13] != 0 or code == 0x30:
            bad(f"record {i}: the prober's guard refused its own stream (guard word {r[13]:#x})")
        if any(tail):
            bad(f"record {i}: words after the {nwords} data words are not zero")
        for name, got, want in (("frame read stream", r[16:59], frames_stream(far, m)),
                                (f"{REG_NAME[reg]} read stream", r[59:63], [NOOP, READ_HEADER[reg], NOOP, NOOP]),
                                ("cleanup stream", r[63:68], CLEANUP)):
            if got != want:
                bad(f"record {i}: the {name} is not the pinned one")
            for p in packets.readonly_problems(got, lo, hi, DATA_WORDS):
                bad(f"record {i}: the {name} is not read-only: {p}")
        derived = 0
        attempted = done = False
        for name, sts, polls in (("frame command", r[3], r[4]), ("frame read", r[5], r[6]), ("register command", fb[0], fb[1]),
                                 ("register read", fb[2], fb[3]), ("cleanup", r[7], r[8])):
            if derived:
                if sts or polls:
                    bad(f"record {i}: the {name} transfer has a status although an earlier transfer failed")
                continue
            if name == "frame read" and m == NONE:
                if sts or polls:
                    bad(f"record {i}: a frame read transfer has a status in an operation that reads nothing")
                continue
            derived = _command_outcome(sts, polls, poll_limit)
            if derived < 0:
                bad(f"record {i}: the {name} transfer's status {sts:08x} after {polls} poll(s) is neither done, failed nor timed out")
                derived = 0xFF
            if derived == 0x20 and sts & ERR_MASK:       # this stage clears no error bit when a transfer begins: it stood there before
                derived = 0x24
            if polls > poll_limit:
                bad(f"record {i}: {polls} polls, above the limit {poll_limit}")
            if polls:
                status_words.append((i, f"the {name} transfer", sts))
            if name == "register command" and derived == 0:
                attempted = True
            if name == "register read" and derived == 0:
                done = True
        survivors = sum(1 for w in data if w == SENTINEL)
        if survivors != r[9]:
            bad(f"record {i}: {survivors} sentinel word(s) in the data, the record says {r[9]}")
        unread = 1 if attempted and fb[4] == SENTINEL else 0
        if fb[5] != unread or (not attempted and fb[4]):
            bad(f"record {i}: the value {fb[4]:08x} / unread flag {fb[5]} do not fit a register read that was {'queued' if attempted else 'never queued'}")
        if derived == 0:
            derived = 0x10 if survivors else 0x11 if any(data[:FRAME]) else 0x14 if unread else 0
        cleared = r[10] if of_list else 0xFFFFFFFF       # in the other reads that word is the reference frame's flag
        own = derived
        if cleared != 0xFFFFFFFF:
            if not after & SEU_ERR:
                bad(f"record {i}: a clearing of bit 5 is recorded ({cleared:08x}) although the status after the read ({after:08x}) does not show it")
            elif own or idle_status(after):
                bad(f"record {i}: bit 5 was cleared ({cleared:08x}) after a read that was not clean (status after it {after:08x})")
        derived = own or idle_status(after) or (idle_status(cleared) if cleared != 0xFFFFFFFF else 0)
        rec["own"] = derived
        status_words.append((i, "after the read", after))
        if cleared != 0xFFFFFFFF:
            status_words.append((i, "after bit 5 was cleared", cleared))
        # a code of a write (0x40 and above) is said of a read whose own transfers were clean: whether it is rightly said is the schedule's to hold
        if code != derived and not (code == 0x23 and own in (0, 0x10, 0x11, 0x14) and cleared == 0xFFFFFFFF) and not (code in WRITE_CODES and derived == 0):
            bad(f"record {i}: code {code:#x}, but its raw words say {derived:#x}")
        rec["measured"] = done and not unread
        if rec["measured"] and reg in FIVE:
            seen[reg].setdefault(fb[4], []).append(i)
        if rec["measured"] and reg == REG_FAR and lay is not None:
            want_far = s2_2_shares.register_after(lay, far, nwords // FRAME - 1)
            if want_far is None:
                bad(f"record {i}: the census does not say what the address register reads after {describe(m)} at {far:#010x}")
            elif fb[4] != want_far:
                bad(f"record {i}: the address register reads {fb[4]:#010x} after {describe(m)} at {far:#010x}; by the census it is {want_far:#010x}")
        if after & SEU_ERR:
            bit5["shown_after_records"].append(i)
            if cleared != 0xFFFFFFFF:
                bit5["cleared_after_records"].append(i)
                if cleared & SEU_ERR:
                    bit5["still_set_after_clearing"].append(i)
            elif derived == 0 and of_list:
                bad(f"record {i}: bit 5 shows in the status after the read ({after:08x}), and nothing is recorded of its clearing")
        digests = [hashlib.sha256(b"".join(struct.pack(">I", w) for w in frame)).hexdigest() for frame in rec["frames"]]
        what = REG_NAME[reg] if is_reg else None if op == NO_OP else ("reading " + "ABC"[op - OP_WREAD]) if OP_WREAD <= op <= OP_WREAD + 2 else op
        entry = {"index": i, "far": f"{far:#010x}", "frames": delivered, "words": nwords, "kind": KINDS.get(kind, kind), "op": what,
                 "register": REG_NAME[reg], "code": f"{code:#x}", "state": r[12], "value_read": f"{fb[4]:#010x}",
                 "int_sts": [f"{x:08x}" for x in (r[3], r[5], fb[0], fb[2], r[7])], "polls": [r[4], r[6], fb[1], fb[3], r[8]],
                 "survivors": survivors, "pad_all_zero": (not any(data[:FRAME])) if nwords else None, "frame_sha256": digests,
                 "int_sts_after": f"{after:08x}"}
        if cleared != 0xFFFFFFFF:
            entry["int_sts_after_clearing_bit_5"] = f"{cleared:08x}"
        out["records"].append(entry)
    out["bit_5"] = bit5

    # ---- the log of accesses to the design, walked against the list the host wrote
    todo = schedule(entries, reads, ref, n_states)
    steps = [(PL_BASE, False, par[26], 2)]               # (address, a write?, the value or None, the stop a wrong reading implies)
    phase_at: list[int] = [0]
    for item in todo:
        if item[0] == "pl" and item[1] >= 1:
            phase_at += [item[3]] * (item[2] - item[1])
    for (kind, off, value), phase in zip([e for e in entries if e[0] != st.A_MARK], phase_at[1:]):
        steps.append((PL_BASE + off, kind == st.A_WRITE, None if kind == st.A_READ else value, 0 if kind != st.A_EXPECT else 11 if phase else 10))
    for i, (word, value) in enumerate(log):
        addr, write = word & ~3, bool(word & 1)
        off = addr - PL_BASE
        if word & 2 or not par[24] <= addr <= par[25] or not 0 <= off < PL_SPAN or (write and not par[19] >> off & 1):
            bad(f"PL access {i}: {'write to' if write else 'read of'} {addr:#010x} is outside what the run may touch")
    walked = {"at": 0}

    def stretch(begin: int, end: int) -> int:
        """Walk the log through one stretch of the list. Returns the stop the design's answers imply: 0 if every
        access of the stretch was made and answered as the list says; -1 if the log is not the list."""
        for at in range(begin, end):
            addr, write, value, code = steps[at]
            if at >= len(log):
                bad(f"the log of PL accesses ends after {len(log)}, where access {at} of the list is due, with nothing in it that ends the run")
                return -1
            got_addr, got_write, got = log[at][0] & ~3, bool(log[at][0] & 1), log[at][1]
            walked["at"] = at + 1
            if (got_addr, got_write) != (addr, write):
                bad(f"PL access {at}: {'a write to' if got_write else 'a read of'} {got_addr:#010x}, where {'a write to' if write else 'a read of'} {addr:#010x} is due")
                return -1
            if write and got != value:
                bad(f"PL access {at}: {got:#010x} written to {addr:#010x}, where {value:#010x} is due")
                return -1
            if not write and value is not None and got != value:
                return code
        return 0

    # ---- the schedule: which record must be which, what the design must have been asked in between, what a write
    #      must have been, and what all that implies for the header
    def healthy(rec: dict) -> bool:
        return rec["own"] == 0 and rec["frames"][:1] == recs[0]["frames"][:1] and rec["value"] == recs[0]["value"]

    def expect(i: int, kind: int, far: int, m: int, repeat: int, op: int) -> dict | None:
        if i >= n:
            bad(f"the records end at {n}; a {KINDS[kind]} of {far:#010x} x{m} (state {repeat}, operation {op:#x}) is missing")
            return None
        rec = recs[i]
        if (rec["kind"], rec["far"], rec["n"], rec["repeat"], rec["op"]) != (kind, far, m, repeat, op):
            bad(f"record {i}: expected the {KINDS[kind]} of {far:#010x} x{m} (state {repeat}, operation {op:#x}), found a "
                f"{KINDS.get(rec['kind'], rec['kind'])} of {rec['far']:#010x} x{rec['n']} (state {rec['repeat']}, operation {rec['op']:#x})")
        return rec

    def read_stop(rec: dict, at: int) -> tuple[int, int, int]:
        return (0x200 | rec["own"] if rec["own"] >= 0x20 else 0x400, 1, at)

    def said(rec: dict, code: int) -> None:
        """The code a record must carry, where the schedule says what it is."""
        if rec["code"] != code:
            bad(f"record {rec['i']}: code {rec['code']:#x}; by its raw words and the records before it, it is {code:#x}"
                + (f" ({WRITE_CODES[code]})" if code in WRITE_CODES else ""))

    regs_before: dict[int, int | None] = {r: None for r in FIVE}
    writes: list[dict] = []
    implied: tuple[int, int, int] | None = None          # status, anomalies, stop record; a negative status: nothing can be derived
    pl_implied = 0
    passes_made = 0
    log_due = False
    i = 0
    rec = expect(0, 2, ref, 1, 0, NO_OP)
    if rec is None:
        implied = (-1, 0, 0)
    elif rec["own"] != 0:
        said(rec, rec["own"]); implied = (0x600 | rec["own"], 0, 0); i = 1
    else:
        said(rec, 0)
        i = 1
        log_due = not failing
        for item in todo:
            if item[0] == "pl":
                pl_implied = stretch(item[1], item[2])
                if pl_implied > 0:
                    implied = (0xA00 | pl_implied, 0, 0xFFFFFFFF); break
                if pl_implied < 0:
                    pl_implied = 0; implied = (-2, 0, 0); break
            elif item[0] == "pass":
                passes_made = item[1] + 1
            elif item[0] == "reg":
                rec = expect(i, 0, ref, NONE, item[2], OP_REG | item[1])
                if rec is None:
                    implied = (-1, 0, 0); break
                i += 1
                said(rec, rec["own"])
                if rec["own"] != 0:
                    implied = read_stop(rec, i - 1); break
                if item[2] == 0:
                    regs_before[item[1]] = rec["value"]
            elif item[0] == "read":
                rec = expect(i, 0, *item[1:])
                if rec is None:
                    implied = (-1, 0, 0); break
                i += 1
                said(rec, rec["own"])
                if rec["own"] != 0:
                    implied = read_stop(rec, i - 1); break
            else:                                        # a write: five records, each only if the one before allows it
                far, flip = block["entries"][item[1]]
                state = item[2]
                w: dict = {"entry": item[1], "state": state, "address": f"{far:#010x}", "records": [], "sent": False,
                           "flip": None if flip == st.FLIP_NONE else {"word": flip >> 8, "bit": flip & 0xFF}}   # the word as the block counts it
                writes.append(w)
                a = expect(i, 0, far, WS_FRAMES, state, OP_WREAD)
                if a is None:
                    implied = (-1, 0, 0); break
                i += 1; w["records"].append(a["i"])
                said(a, a["own"])
                if a["own"] != 0:
                    implied = read_stop(a, i - 1); break
                b = expect(i, 0, far, WS_FRAMES, state, OP_WREAD + 1)
                if b is None:
                    implied = (-1, 0, 0); break
                i += 1; w["records"].append(b["i"])
                if b["own"] != 0:
                    said(b, b["own"]); implied = read_stop(b, i - 1); break
                w["b_is_a"] = b["frames"] == a["frames"]
                if not w["b_is_a"]:
                    said(b, C_W_UNSTABLE); implied = (0xB00 | C_W_UNSTABLE, 1, i - 1); break
                said(b, 0)
                wr = expect(i, KIND_WRITE, far, WS_FRAMES, state, item[1])
                if wr is None:
                    implied = (-1, 0, 0); break
                i += 1; w["records"].append(wr["i"])
                if wr["flip"] != flip:
                    bad(f"record {wr['i']}: the write's record names the flip {wr['flip']:#x}; the write list has {flip:#x}")
                gate = (1 if regs_before[REG_IDCODE] is None or regs_before[REG_IDCODE] & ID_MASK != par[P_IDCODE]
                        else 2 if regs_before[REG_CTL0] != par[P_CTL0] else 3 if regs_before[REG_COR1] != par[P_COR1] else 0)
                if gate:
                    w["gate_that_did_not_hold"] = GATES[gate]
                    said(wr, C_W_GATE)
                    if wr["guard"] != gate:
                        bad(f"record {wr['i']}: the gate recorded is {wr['guard']:#x}; by the registers read before the first state it is {gate} ({GATES[gate]})")
                    if wr["sent"] or any(wr["stream"]):
                        bad(f"record {wr['i']}: A WRITE WAS SENT, OR A STREAM BUILT, ALTHOUGH A GATE DID NOT HOLD")
                    implied = (0xB00 | C_W_GATE, 1, i - 1); break
                want = stream_of(regs_before[REG_IDCODE] & ID_MASK, far, b["frames"], flip)
                if third_form:                            # the bits the entry names in places of the third kind go out as the other value than reading B has
                    want = want[:WS_DATA] + s4_block3.with_other(want[WS_DATA:WS_DATA + WS_FRAMES * FRAME], block["sent_other"][item[1]]) + want[WS_DATA + WS_FRAMES * FRAME:]
                    w["sent_other_than_read"] = [{"frame": "the one written" if name >> 8 < FRAME else "the one after it", "word": (name >> 8) % FRAME, "bit": name & 0xFF}
                                                 for name in block["sent_other"][item[1]]]
                wrong = [k for k in range(WS_WORDS) if wr["stream"][k] != want[k]]
                policy = packets.write_problems(wr["stream"], set(block["fars"]), par[P_IDCODE])
                w["stream_is_the_plan_s"] = not wrong and not policy
                w["sent"] = wr["sent"]
                if wrong or policy:
                    w["stream_differs_at_words"] = wrong[:BITS_LISTED]
                    if wr["sent"]:
                        bad(f"record {wr['i']}: A STREAM WAS SENT THAT IS NOT THE ONE A WRITE MAY BE: it differs from reading B with the planned flip at "
                            f"{len(wrong)} word(s) {wrong[:8]}" + ("; " + "; ".join(policy[:3]) if policy else ""))
                    if not wr["guard"]:
                        bad(f"record {wr['i']}: the buffer was not the stream of the plan (word(s) {wrong[:8]}), and the prober's guard did not refuse it")
                    said(wr, C_W_REFUSED if not wr["sent"] else wr["own"] or 0)
                    implied = (0xB00 | C_W_REFUSED, 1, i - 1) if not wr["sent"] else (-2, 0, 0); break
                if wr["guard"]:
                    bad(f"record {wr['i']}: the prober refused (guard word {wr['guard']:#x}) a buffer that is the stream of the plan")
                    said(wr, C_W_REFUSED)
                    if wr["sent"]:
                        bad(f"record {wr['i']}: a transfer was queued although the guard refused")
                    implied = (0xB00 | C_W_REFUSED, 1, i - 1); break
                said(wr, wr["own"])
                if wr["own"] != 0:
                    implied = (0x200 | wr["own"] if wr["own"] >= 0x20 else 0x400, 1, i - 1); break
                c = expect(i, 0, far, WS_FRAMES, state, OP_WREAD + 2)
                if c is None:
                    implied = (-1, 0, 0); break
                i += 1; w["records"].append(c["i"])
                if c["own"] != 0:
                    said(c, c["own"]); implied = read_stop(c, i - 1); break
                got = c["frames"][0] + c["frames"][1]
                sent_frames = wr["stream"][WS_DATA:WS_DATA + WS_FRAMES * FRAME]
                differ = [(k // FRAME, k % FRAME, b_) for k in range(len(got)) for b_ in range(32) if (got[k] ^ sent_frames[k]) >> b_ & 1]
                w["c_is_what_was_sent"] = not differ
                names = set(block["names"][item[1]]) if second_form else set()     # the bits this entry names: counted over the two frames
                unnamed = [(f, wd, b_) for f, wd, b_ in differ if (f * FRAME + wd) << 8 | b_ not in names]
                if second_form:
                    w["names"] = [{"frame": "the one written" if name >> 8 < FRAME else "the one after it", "word": (name >> 8) % FRAME, "bit": name & 0xFF}
                                  for name in sorted(names)]
                    w["c_is_what_was_sent_but_for_bits_named"] = not unnamed
                if differ:
                    w["c_differs"] = [{"frame": "the one written" if f == 0 else "the one after it", "word": wd, "bit": b_,
                                       **({"named": (f * FRAME + wd) << 8 | b_ in names} if second_form else {})} for f, wd, b_ in differ[:BITS_LISTED]]
                    w["c_differs_in_bits"] = len(differ)
                    if second_form:
                        w["c_differs_in_bits_not_named"] = len(unnamed)
                if unnamed:
                    said(c, C_W_NOT_AS_SENT); implied = (0xB00 | C_W_NOT_AS_SENT, 1, i - 1); break
                said(c, 0)
                s_ = expect(i, 0, ref, NONE, state, OP_REG | REG_STAT)
                if s_ is None:
                    implied = (-1, 0, 0); break
                i += 1; w["records"].append(s_["i"])
                if s_["own"] != 0:
                    said(s_, s_["own"]); implied = read_stop(s_, i - 1); break
                w["stat_after"] = f"{s_['value']:#010x}"
                if s_["value"] != regs_before[REG_STAT]:
                    said(s_, C_W_STAT); implied = (0xB00 | C_W_STAT, 1, i - 1); break
                said(s_, 0)
                w["whole"] = True
        if not implied:
            f = expect(i, 3, ref, 1, n_states, NO_OP)
            if f is None:
                implied = (-1, 0, 0)
            else:
                i += 1
                said(f, f["own"])
                if f["ref_equal"] != (1 if healthy(f) else 0):
                    bad(f"record {f['i']}: the final reference flag is {f['ref_equal']:#x}, the data say {int(healthy(f))}")
                implied = (1, 0, 0xFFFFFFFF) if healthy(f) else (0x200 | f["own"] if f["own"] >= 0x20 else 0x300, 0, i - 1)
    if i != n:
        bad(f"{n - i} record(s) after the point where the schedule ends (record {i})")
    if implied[0] >= 0:
        if status != implied[0]:
            bad(f"the header's status is {status:#x}; the records and the log imply {implied[0]:#x}")
        if anomalies != implied[1]:
            bad(f"the header counts {anomalies} anomalies; the records show {implied[1]}")
        if stop_record != implied[2]:
            bad(f"the header's stop record is {stop_record:#x}; the records imply {implied[2]:#x}")
    for rec in recs:
        if rec["kind"] in (3, KIND_WRITE) or (rec["kind"] == 0 and not rec["op"] & OP_REG):
            continue                                     # the final reference read has its flag; a read of the list, a reading of a write and a write have the status after the clearing there
        if rec["ref_equal"] != 0xFFFFFFFF:
            bad(f"record {rec['i']}: a health flag on a {KINDS.get(rec['kind'], rec['kind'])} read")
    if not log_due and (log or plb[2] or plb[3] != 0xFFFFFFFF):
        bad("the PL block shows an access to the design in a run that never came to it")
    if log_due:
        if walked["at"] != len(log):
            bad(f"{len(log) - walked['at']} access(es) to the design after the point where the list ends or the run must have ended (access {walked['at']})")
        if plb[2] != pl_implied:
            bad(f"the PL block's code is {plb[2]:#x} ({PL_CODES.get(plb[2], 'unknown')}); its log implies {pl_implied:#x} ({PL_CODES[pl_implied]})")
        if plb[3] != (len(log) if plb[2] else 0xFFFFFFFF):
            bad(f"the PL block says it stopped at access {plb[3]:#x}; with {len(log)} accesses and code {plb[2]:#x} that is not so")
    out["writes"] = [{k: v for k, v in w.items()} for w in writes]
    status_words.append((n, "the header, after the run", sts1))

    c = {"out": out, "known": known, "par": par, "status": status, "anomalies": anomalies, "plb": plb, "log": log, "todo": todo,
         "passes_made": passes_made, "n_states": n_states, "n_list": n_list, "reads": reads, "entries": entries, "block": block, "recs": recs,
         "seen": seen, "writes": writes, "status_words": status_words, "planned": planned}
    if rest is not None:
        return rest(c)
    if status != 1:
        bad(f"the run did not complete: status {status:#x}")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


# ------------------------------------------------------------------ the step: S4.0 and S4.1 (docs/s4_plan.md, section 14)

def registers_of(seen: dict, bad, whole: bool) -> dict:
    """The five registers: each read the same before the first state and after the last; what the words say."""
    out: dict = {}
    for r in FIVE:
        values = seen[r]
        entry: dict = {"values": {f"{v:#010x}": where for v, where in sorted(values.items())}}
        if len(values) > 1:
            bad(f"{REG_NAME[r]} does not read the same every time: " + ", ".join(f"{v:#010x} in record(s) {where}" for v, where in sorted(values.items())))
        if len(values) == 1:
            v = next(iter(values))
            entry["value"] = f"{v:#010x}"
            if r == REG_CTL0:
                entry["bits_set"] = [f"{b} {CTL0_BITS.get(b, 'not in table 5-27')}" for b in range(31, -1, -1) if v >> b & 1]
            elif r == REG_COR0:
                entry.update(fields(v, COR0_FIELDS))
            elif r == REG_COR1:
                entry.update(fields(v, COR1_FIELDS))
                entry["RBCRC_EN"] = v >> 8 & 1
                entry["by_the_register_s_word"] = ("continuous readback CRC is enabled (bit 8 set)" if v >> 8 & 1
                                                   else "continuous readback CRC is not enabled (bit 8 clear)")
            elif r == REG_STAT:
                entry["bits_named_in_the_plan"] = {name: v >> b & 1 for b, name in STAT_NAMED.items()}
            elif r == REG_IDCODE:
                entry["without_its_four_highest_bits"] = f"{v & ID_MASK:08x}"
        if whole and sum(len(where) for where in values.values()) < 2:
            bad(f"{REG_NAME[r]} was not read cleanly both before the first state and after the last")
        out[REG_NAME[r]] = entry
    return out


def cell_at(ram_map: dict) -> dict[tuple[int, int, int], int]:
    """S2.3's map by place: (address, word, bit) -> the cell of the RAM whose place it is."""
    out: dict[tuple[int, int, int], int] = {}
    for e in ram_map["entries"]:
        far, word, bit = e["address"].split("/")
        out[(int(far, 16), int(word), int(bit))] = e["cell"]
    return out


def step(c: dict, kind: str) -> dict:
    """What a run of S4.0, S4.1 or S4.2 is held to beyond the stage: `kind` one of s4_1_states.KINDS."""
    out, known, par, log, recs, todo = c["out"], c["known"], c["par"], c["log"], c["recs"], c["todo"]
    status, anomalies, plb, reads, entries, block, writes = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"], c["block"], c["writes"]
    bad = out["problems"].append

    # ---- the lists and the block: the step's own for this design, from the design's record, the census and what S2 stored
    plan = None
    try:
        if known and all(k in known for k in ("registers", "census", "ram_map", "srl_map")):
            plan = st.plan(kind, known, known["census"], known["ram_map"], known["srl_map"])
    except (ValueError, KeyError, TypeError, IndexError) as e:
        bad(f"the plan of the step cannot be made from what was given: {type(e).__name__}: {e}")
    whole = False
    if plan is None:
        if not any("the plan of the step" in p for p in out["problems"]):
            bad("the design's record, the census, or what S2.3 and S2.4 stored was not given: the run cannot be held to the step's plan")
    else:
        if reads != plan["reads"]:
            bad("the list of reads is not the one the step has")
        if entries != [(k_, a - PL_BASE if k_ != st.A_MARK else 0, v) for k_, a, v in plan["entries"]]:
            bad("the list of accesses is not the one the step has for this design")
        if c["planned"][32 + len(reads) + 2 * len(entries):] != plan["wblk"]:
            bad("the write block is not the one the step has")
        if block["places"] and kind not in st.FLIPS:
            bad("the write block names a place that may be flipped: no run of S4.0 or S4.1 changes a bit")
        if par[19] != plan["may_write"]:
            bad(f"the run's word of what it may write is {par[19]:#010x}; the step writes {plan['may_write']:#010x}")
        if par[P_WRITES] != plan["writes"]:
            bad(f"the run makes {par[P_WRITES]} write(s); the step makes {plan['writes']}")
        whole = (status == 1 and c["passes_made"] == c["n_states"] == len(plan["states"]) and len(log) == len(plan["log"])
                 and len(recs) == plan["records"] and all(r["code"] == 0 for r in recs))

    # ---- the design from its own side: every reading again from the log, by the plan's states and by nothing the list says
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": PL_CODES.get(plb[2], "unknown"), "states_gone_through": c["passes_made"]}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    if plan is not None:
        reg = st9.registers(known)
        loaded = st9.srl_words(known)
        ram: list[int | None] = [0] * st9.DEPTH if kind != st.NONE else [None] * st9.DEPTH   # s2a loads its RAM with zero; S2.3's state writes it first
        ram_addr = srl_addr = None
        ram_in_state: dict[int, list] = {}                # S4.2: what the RAM holds when the frames of a state are read, by the log and the writes
        read_at_the_cell: list[str] = []                  # S4.2: what the design read at the address of the cell turned over, every time
        made = 0
        counter: list[int] = []
        back: list[int] = []
        stood = 0
        # S4.2: where in the log a write of the schedule stands, and which cell the bit it turns over is by S2.3's map;
        # and where the frames of a state are read. Taken from the schedule and the write list — nothing from what the
        # list expects. (What the RAM holds in a state is taken where its frames are read, and not where the state
        # ends: a run that stops in the readings after the frames has read them, and they are held like any other —
        # the review of 847d898, docs/s4_plan.md, section 27.)
        events: list[tuple[int, str, int]] = []
        if kind in st.FLIPS:
            try:
                where = cell_at(known["ram_map"])
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                where = {}
                bad(f"S2.3's map of the RAM cannot be read by place: {type(e).__name__}: {e}")
            at = 1
            for item in todo:
                if item[0] == "pl":
                    at = item[2]
                elif item[0] == "read" and item[4] == 0:
                    events.append((at, "frames", item[3]))
                elif item[0] == "write" and block["entries"][item[1]][1] != st.FLIP_NONE:
                    far, flip = block["entries"][item[1]]
                    n_cell = where.get((far, flip >> 8, flip & 0xFF))
                    if n_cell is None:
                        bad(f"the write list turns over word {flip >> 8} bit {flip & 0xFF} of {far:#010x}, which S2.3's map has as no cell of the RAM")
                    else:
                        events.append((at, "turn", n_cell))
        due = 0
        turns: list[int] = []
        the_cells = sorted({n_cell for _, what, n_cell in events if what == "turn"})

        def come_to(at: int) -> None:
            """Everything the schedule has before access `at`: a bit turned over turns the cell over; the frames of a
            state are read, and what the RAM holds then is what they are held to."""
            nonlocal due
            while due < len(events) and events[due][0] <= at:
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
            elif addr == reg["RAM_DATA"]:
                if ram_addr is None or ram_addr >= st9.DEPTH or ram[ram_addr] is None:
                    bad(f"PL access {at}: the RAM read at an address ({ram_addr}) the log has not set or not written")
                elif value != ram[ram_addr] and kind in st.FLIPS:
                    bad(f"PL access {at}: the RAM reads {value:#x} at address {ram_addr}; by what user logic wrote and the {len(turns)} write(s) of a bit "
                        f"before it, it holds {ram[ram_addr]:#x}")
                elif value != ram[ram_addr]:
                    bad(f"PL access {at}: the RAM reads {value:#x} at address {ram_addr}; by the log user logic left {ram[ram_addr]:#x} there"
                        + (" — after the write" if any(w.get("sent") for w in writes) else ""))
                if ram_addr is not None and any(n_ % st9.DEPTH == ram_addr for n_ in the_cells):
                    read_at_the_cell.append(f"{value:x}")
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
                elif counter and (value - counter[-1]) % 2 ** 32 > COUNTER_STEP_MAX:
                    back.append(at)
                    bad(f"PL access {at}: the counter read {counter[-1]:#010x} and then {value:#010x} — "
                        + ("it went back" if value < counter[-1] else f"it went on by {value - counter[-1]}, more than {COUNTER_STEP_MAX}")
                        + ": the design began again, or its clock is not the one it had" + (" — after the write" if any(w.get("sent") for w in writes) else ""))
                counter.append(value)
            else:
                bad(f"PL access {at}: {'a write to' if write else 'a read of'} {addr:#010x}, which no run of this step makes")
        pl.update(writes_to_the_ram_by_user_logic=made, counter_readings=len(counter), counter_stood=stood, counter_not_a_step_at=back,
                  counter=[f"{v:#010x}" for v in counter], counter_largest_step=max(((b - a) % 2 ** 32 for a, b in zip(counter, counter[1:])), default=None),
                  ram_held=[f"{v:x}" if v is not None else "?" for v in ram])
        if kind in st.FLIPS:
            # Where the log ends: frames the schedule reads there are held to the RAM as it then is. A write that stands
            # there is followed by no access: nothing in the log says whether it turned the cell over, and it is not
            # counted among the bits turned over (the same review: a write that was refused was counted).
            while due < len(events) and events[due][0] <= len(log) and events[due][1] == "frames":
                ram_in_state[events[due][2]] = list(ram)
                due += 1
            pl.update(bits_turned_over_by_writes=len(turns), cells_turned_over=the_cells, read_at_the_address_of_the_cell=read_at_the_cell,
                      ram_when_the_frames_of_each_state_are_read=["".join(f"{v:x}" for v in ram_in_state[k]) for k in sorted(ram_in_state)])
            for k in sorted(ram_in_state):
                if k < len(plan["states"]) and ram_in_state[k] != plan["states"][k]["ram"]:
                    differ = [a for a in range(st9.DEPTH) if ram_in_state[k][a] != plan["states"][k]["ram"][a]]
                    bad(f"state {k}: by what user logic wrote and the bits the writes turned over, the RAM holds {ram_in_state[k][differ[0]]:#x} at address "
                        f"{differ[0]} when its frames are read; the step's state has {plan['states'][k]['ram'][differ[0]]:#x} there ({len(differ)} address(es) differ)")
        if whole and kind != st.NONE and made != (st9.DEPTH if kind in st.SETS_THE_RAM else 0):
            bad(f"user logic made {made} write(s) to the RAM; the run `{kind}` makes {st9.DEPTH if kind in st.SETS_THE_RAM else 0}")
    out["pl"] = pl

    # ---- the five registers, and the words the run was given for three of them
    registers = registers_of(c["seen"], bad, whole)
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
        if par[P_IDCODE] != int(under["IDCODE"], 16) & ID_MASK:
            bad(f"the IDCODE word the run was given is {par[P_IDCODE]:08x}; what S3.0 read, without its four highest bits, is {int(under['IDCODE'], 16) & ID_MASK:08x}")
        if par[P_CTL0] != int(under["CTL0"], 16):
            bad(f"the CTL0 word the run was given is {par[P_CTL0]:08x}; S3.0 read {under['CTL0']}")
    out["registers_held_to"] = held
    cor1 = registers["COR1"].get("value")
    if kind == st.NONE:
        if par[P_COR1]:
            bad("a run with no write was given a word for COR1: nothing has read the register before it")
        out["finding"] = ({"COR1": cor1, "RBCRC_EN": registers["COR1"].get("RBCRC_EN"),
                           "what_follows": ("S4 STOPS HERE: the device reads itself back in the background (docs/s4_plan.md, section 5)"
                                            if registers["COR1"].get("RBCRC_EN") else
                                            "the word S4.1's runs are given for COR1" + ("" if cor1 is None or int(cor1, 16) == 0 else
                                                                                         "; it is not zero: S4.1 waits for the owner (outcome 3)"))}
                          if cor1 is not None else {"COR1": None, "what_follows": "COR1 was not read cleanly: there is no word to give S4.1"})
    else:
        in_s4_0 = known.get("cor1_in_s4_0") if isinstance(known, dict) else None
        if not isinstance(in_s4_0, str):
            bad("what COR1 read in S4.0 was not given: a run that writes is held to it")
        else:
            if par[P_COR1] != int(in_s4_0, 16):
                bad(f"the COR1 word the run was given is {par[P_COR1]:08x}; S4.0 read {in_s4_0}")
            if int(in_s4_0, 16) >> 8 & 1:
                bad("COR1 as S4.0 read it has RBCRC_EN set: no run of S4.1 is made under it (docs/s4_plan.md, section 5)")
            for got in registers["COR1"]["values"]:       # every value this run read, also in a run that never came to its write
                if int(got, 16) != int(in_s4_0, 16):
                    bad(f"COR1 reads {got}; S4.0 read {in_s4_0}" + (" — RBCRC_EN IS SET: the device reads itself back in the background, and S4 stops (docs/s4_plan.md, section 5)"
                                                                       if int(got, 16) >> 8 & 1 else ""))
            out["registers_held_to"]["COR1"] = in_s4_0

    # ---- the frames: every frame of the list, in every state, bit for bit against the first state's
    frames: dict = {"states_read": 0, "frames_a_state": sum(m for _, m in reads), "differ": [], "bits_that_differ": 0}
    by_state: dict[int, dict[int, list[int]]] = {}
    for rec in recs:
        if rec["kind"] == 0 and rec["op"] < 0x100 and rec["code"] == 0:
            for j, frame in enumerate(rec["frames"]):
                by_state.setdefault(rec["repeat"], {})[rec["far"] + j] = frame
    frames["states_read"] = len(by_state)
    # S4.2: the places that must read otherwise in a state than in state 0 — those of the cells the RAM holds otherwise
    # when the frames of that state are read, by the log and the writes (above) and by S2.3's map
    turned_in: dict[int, set] = {}
    if kind in st.FLIPS and plan is not None and 0 in ram_in_state:
        for k, held in ram_in_state.items():
            turned_in[k] = {at for at, n_ in where.items() if st9.cell(held, n_) != st9.cell(ram_in_state[0], n_)}
        frames["turned_over"] = []
    if 0 in by_state:
        for s in sorted(by_state):
            for far in sorted(by_state[s]):
                if s == 0 or far not in by_state[0]:
                    continue
                bits = [(w, b) for w in range(FRAME) for b in range(32) if (by_state[s][far][w] ^ by_state[0][far][w]) >> b & 1]
                if kind in st.FLIPS:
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
                elif bits:
                    frames["bits_that_differ"] += len(bits)
                    if len(frames["differ"]) < BITS_LISTED:
                        frames["differ"].append({"state": s, "frame": f"{far:#010x}", "bits": len(bits), "listed": [{"word": w, "bit": b} for w, b in bits[:8]]})
                    bad(f"state {s}: the frame {far:#010x} differs from its reading in state 0 in {len(bits)} bit(s)")
    if kind == st.NONE:
        base = known.get("frames_of_s2_3_state_0") if isinstance(known, dict) else None
        if not isinstance(base, dict) or not base:
            bad("the frames S2.3's code run stored for its first state were not given: this run's cannot be held to them")
        elif 0 in by_state:
            compared = 0
            for far, frame in sorted(by_state[0].items()):
                want = base.get(f"{far:#010x}")
                if want is None:
                    bad(f"S2.3's code run has no reading of {far:#010x} in its first state")
                    continue
                compared += 1
                bits = [(w, b) for w in range(FRAME) for b in range(32) if (frame[w] ^ want[w]) >> b & 1]
                if bits:
                    frames["bits_that_differ"] += len(bits)
                    bad(f"the frame {far:#010x} differs from what S2.3's code run stored for that state in {len(bits)} bit(s): "
                        + ", ".join(f"word {w} bit {b}" for w, b in bits[:8]))
            frames["held_to_s2_3_s_first_state"] = compared
            if whole and compared != frames["frames_a_state"]:
                bad(f"{compared} frame(s) were held to S2.3's; the state reads {frames['frames_a_state']}")
    # a run that sets every cell of the RAM: its frames against S2.3's for the RAM all zero, and the bits that differ
    # against S2.3's map — every cell at its place, nothing else, in every state; and the frame written among them
    if kind == st.ONES:
        base = known.get("frames_of_s2_3_state_0") if isinstance(known, dict) else None
        if not isinstance(base, dict) or not base:
            bad("the frames S2.3's code run stored for its first state were not given: it cannot be shown that the frame written is not the frame loaded")
        elif plan is not None:
            try:
                against = against_the_base(by_state, base, known["ram_map"], plan["states"][0]["ram"], plan["write"]["address"])
            except (ValueError, KeyError, TypeError, IndexError) as e:
                bad(f"the frames cannot be held to S2.3's map of the RAM: {type(e).__name__}: {e}")
            else:
                frames["against_s2_3_s_first_state"] = against["said"]
                for p in against["problems"]:             # a state not held is among them; that every state was read is held below
                    bad(p)
    # S4.2: the same in every state of both runs, each state held to what the RAM holds when its frames are read
    if kind in st.FLIPS:
        base = known.get("frames_of_s2_3_state_0") if isinstance(known, dict) else None
        if not isinstance(base, dict) or not base:
            bad("the frames S2.3's code run stored for its first state were not given: the frames cannot be held to the cells the RAM holds")
        elif plan is not None:
            said_of: list[dict] = []
            try:
                for k in sorted(by_state):
                    if k not in ram_in_state:               # frames of a state the log does not come to: held to nothing, and said
                        bad(f"state {k}: frames of it were read, and the log of the accesses does not come to where the schedule reads them")
                        continue
                    against = against_the_base({k: by_state[k]}, base, known["ram_map"], ram_in_state[k], plan["write"]["address"])
                    said_of += [dict(x, cells_the_ram_holds_set=against["said"]["cells_the_state_sets"]) for x in against["said"]["states"]]
                    for p in against["problems"]:
                        bad(p)
            except (ValueError, KeyError, TypeError, IndexError) as e:
                bad(f"the frames cannot be held to S2.3's map of the RAM: {type(e).__name__}: {e}")
            else:
                frames["against_s2_3_s_first_state"] = {"frames_s2_3_stored": len(base), "states": said_of}
    # the two frames of a write, as its own readings have them: A, B and C against the same frames in state 0 — with
    # the bits the writes before it turned over (S4.2; in every other run there are none)
    over: list[tuple[int, int, int]] = []
    for w in writes:
        if w.get("whole") and 0 in by_state:
            far = int(w["address"], 16)
            a = recs[w["records"][0]]["frames"]
            for j in range(WS_FRAMES):
                want_a = list(by_state[0][far + j]) if far + j in by_state[0] else None
                for f, wd, b_ in over:
                    if want_a is not None and f == far + j:
                        want_a[wd] ^= 1 << b_
                if want_a is not None and a[j] != want_a:
                    bad(f"the write in state {w['state']}: reading A of {far + j:#010x} is not the frame as state 0 read it"
                        + (", with the bit(s) the writes before it turned over" if over else ""))
            if w["flip"] is not None:
                over.append((far, w["flip"]["word"], w["flip"]["bit"]))
    if whole and frames["states_read"] != c["n_states"]:
        bad(f"frames were read cleanly in {frames['states_read']} state(s); the run has {c['n_states']}")
    out["frames"] = frames

    # ---- the writes
    if plan is not None and whole:
        if len(writes) != plan["writes"] or any(not w.get("whole") for w in writes):
            bad(f"the run made {sum(1 for w in writes if w.get('whole'))} whole write(s); the step makes {plan['writes']}")
        for w in writes:
            if kind in st.FLIPS:
                due_flip = {"word": plan["write"]["flip"] >> 8, "bit": plan["write"]["flip"] & 0xFF}
                if w["flip"] != due_flip:
                    bad(f"the write in state {w['state']} turns over {w['flip']}; the step turns over word {due_flip['word']} bit {due_flip['bit']}")
            elif w["flip"] is not None:
                bad(f"the write in state {w['state']} changes a bit: no run of S4.0 or S4.1 does")
            if plan["write"] and int(w["address"], 16) != plan["write"]["address"]:
                bad(f"the write is at {w['address']}; the step writes {plan['write']['address']:#010x}")

    # S4.2: the bit at the place, as reading B has it before each write and reading C after it. Before the first write
    # it is what the cell holds by the step's state and the map; a write turns it over.
    if kind in st.FLIPS and plan is not None:
        word, bit = plan["write"]["flip"] >> 8, plan["write"]["flip"] & 0xFF
        for k, w in enumerate(writes):
            if len(w["records"]) < 2 or "b_is_a" not in w:
                continue
            before = recs[w["records"][1]]["frames"][0][word] >> bit & 1
            out["writes"][k]["bit_at_the_place_before"] = before
            if len(w["records"]) >= 4 and "c_is_what_was_sent" in w:
                out["writes"][k]["bit_at_the_place_after"] = recs[w["records"][3]]["frames"][0][word] >> bit & 1
            if before != plan["write"]["bit_before"] ^ (w["entry"] & 1):
                bad(f"the write in state {w['state']}: the bit at the place reads {before} before it; by the step's state and S2.3's map it is "
                    f"{plan['write']['bit_before'] ^ (w['entry'] & 1)}")

    # ---- the status words: an edge of INIT, where the header had none before the run
    edges = [(i, what, sts) for i, what, sts in c["status_words"] if sts & INIT_EDGES & ~c["status_words"][0][2]]
    out["init_edges"] = [{"record": i, "where": what, "int_sts": f"{sts:08x}"} for i, what, sts in edges[:BITS_LISTED]]
    stood_before = c["status_words"][0][2] & INIT_EDGES
    out["init_edges_before_the_run"] = f"{stood_before:#x}"
    if stood_before and kind != st.NONE:
        bad(f"INT_STS before the run ({c['status_words'][0][2]:08x}) already records an edge of INIT (bits {stood_before:#x}): the bit stays, "
            "and an edge of that kind after the write cannot be seen in it")
    if edges:
        first = edges[0]
        bad(f"an edge of INIT is recorded in INT_STS ({first[2]:08x}, {first[1]}, record {first[0]}) that was not there before the run"
            + (" — after a write" if any(w.get("sent") and w["records"][2] <= first[0] for w in writes if len(w["records"]) > 2) else ""))

    out["run"] = {"kind": kind, "states": [s["name"] for s in plan["states"]] if plan else None, "went_through": whole,
                  "what_it_cannot_show": None if kind == st.NONE else "that a frame was written: a frame sent back as read and taken leaves the readings "
                                                                     "a frame sent and ignored leaves (docs/s4_plan.md, section 14)"}
    if kind in st.FLIPS:
        out["run"]["what_it_cannot_show"] = ("anything of a cell but the one turned over, or of another frame as the target of a write; whether the second "
                                             "frame of the stream is written (docs/s4_plan.md, section 24)")
        out["run"]["cell"] = plan["write"]["cell"] if plan else None
    if status != 1:
        code = status & 0xFF
        bad(f"the run did not complete: status {status:#x}"
            + (f" ({WRITE_CODES[code]})" if status & 0xF00 == 0xB00 and code in WRITE_CODES else
               f" ({MARK_STOP})" if status == 0xB00 | C_W_MARK else
               f" ({PL_CODES[code]})" if status & 0xF00 == 0xA00 and code in PL_CODES else ""))
    if anomalies and status == 1:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def against_the_base(by_state: dict, base: dict, ram_map: dict, ram: list[int], written: int) -> dict:
    """The frames a run read, state by state, against the frames S2.3's code run stored for its first state — the RAM
    all zero, which is the RAM as loaded — and the bits that differ against S2.3's map of the RAM's cells.

    `by_state`: {state: {address: 101 words}}; `base`: {"0x…": 101 words}; `ram`: what the RAM holds in this run, a
    value an address; `written`: the address the run writes. Held, in every state: each of the map's frames was read
    and S2.3 stored it; every cell the run's state sets differs from the base at the place the map has for it; and
    no other bit of any frame S2.3 stored differs. Whether a cell reads one or zero where it is set is not asked:
    the map says where a cell is, and a set cell is one that does not read as it did when the RAM was all zero.
    Returns what is said in the verdict, and the problems."""
    place: dict[tuple[int, int, int], int] = {}
    for e in ram_map["entries"]:
        far, word, bit = e["address"].split("/")
        at = (int(far, 16), int(word), int(bit))
        if at in place or not 0 <= at[1] < FRAME or not 0 <= at[2] < 32:
            raise ValueError(f"the stored map has the place {e['address']} twice, or it is no place of a frame")
        place[at] = e["cell"]
    if sorted(place.values()) != list(range(st9.MEMORIES * st9.DEPTH)):
        raise ValueError("the stored map does not have every cell of the RAM once")
    are_set = {at for at, n in place.items() if st9.cell(ram, n)}
    of_the_map = sorted({at[0] for at in place})
    there = {at for at in place if at[0] == written}
    said: dict = {"frames_s2_3_stored": len(base), "cells_the_state_sets": len(are_set), "states": [],
                  "frame_written": {"address": f"{written:#010x}", "cells": len(there), "cells_the_state_sets": len(there & are_set)}}
    problems: list[str] = []
    for s in sorted(by_state):
        missing = [far for far in of_the_map if far not in by_state[s] or f"{far:#010x}" not in base]
        if missing:
            problems.append(f"state {s}: the frame {missing[0]:#010x}, in which S2.3 found cells of the RAM, was not read, or S2.3's code run stored no reading of it")
            continue
        held = [far for far in sorted(by_state[s]) if f"{far:#010x}" in base]
        differ = {(far, w, b) for far in held for w in range(FRAME) for b in range(32) if (by_state[s][far][w] ^ base[f"{far:#010x}"][w]) >> b & 1}
        other, same = sorted(differ - are_set), sorted(are_set - differ)
        said["states"].append({"state": s, "frames_held": len(held), "bits_that_differ": len(differ), "of_them_cells_the_state_sets": len(differ & are_set),
                               "in_the_frame_written": sum(1 for at in differ if at[0] == written)})
        if other:
            far, w, b = other[0]
            problems.append(f"state {s}: {len(other)} bit(s) differ from what S2.3 stored for the RAM all zero that are no cell this run sets — the first: "
                            f"{far:#010x}, word {w}, bit {b}" + (f", which the map has as cell {place[other[0]]}" if other[0] in place else ""))
        if same:
            far, w, b = same[0]
            problems.append(f"state {s}: {len(same)} cell(s) of the RAM read as S2.3 stored them for the RAM all zero, and this run sets them — the first: "
                            f"cell {place[same[0]]} at {far:#010x}, word {w}, bit {b}")
    return {"said": said, "problems": problems}


def judge_kind(words: list[int], known: dict | None, planned: list[int], kind: str) -> dict:
    """Something that is no record at all — what a file that is JSON and holds `true` gives — is nothing known, and the
    verdict says what is missing."""
    return judge(words, known if isinstance(known, dict) else None, planned, rest=lambda c: step(c, kind))


def frames_of_state_0(words: list[int]) -> dict:
    """From a stored result of stage 9 (S2.3's code run): the frames its first state read, by address — {"0x…": 101
    words}. Read from the raw words: the records after the reference frame and CTL0, as many as the list has reads."""
    par = words[32:64]
    hdr = words[7]
    out: dict = {}
    for k in range(par[16]):
        r = words[hdr + (2 + k) * REC: hdr + (3 + k) * REC]
        if len(r) != REC or r[1] != 0 or r[2] != 0 or r[12] != 0 or r[15] != k:
            raise ValueError(f"record {2 + k} of the stored result is not read {k} of its first state, read cleanly")
        for j in range(r[14]):
            out[f"{r[0] + j:#010x}"] = r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)]
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[2] not in st.KINDS:
        print(__doc__); return 2
    import s1a_run
    name = {st.NONE: "s4_0", st.LOADED: "s4_1a", st.SET: "s4_1b", st.ONES: "s4_1c", st.UP: "s4_2a", st.DOWN: "s4_2b"}[argv[2]]
    try:
        words = load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print("the result is not a whole number of words"); return 2
    exp = s1a_run.set_of(name)
    verdict = judge_kind(words, s1a_run.known_for(name), s1a_run.planned_words(exp), argv[2])
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
