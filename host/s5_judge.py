#!/usr/bin/env python3
"""Judge the result of a run of S5.1 to S5.3 — docs/s5_plan.md, sections 4, 5 and 11.

    s5_judge.py <result.bin> <member> [<share>]        a share for the members that are read whole

A run of these steps is a run of stage 9 with one state, and everything a run of that stage is held to whatever its
states are is judged by the judge of S2.3 (s2_3_judge.judge, which this one calls): the header, the gates, every
record from its raw words, the streams, the status after every read and the clearing of bit 5, the log of accesses
against the list, the schedule and what it implies for the header.

What is judged here is the design's side — the family s5a, 512 LUTs that nothing in a run changes — from the log:

  * What every LUT holds is put together from the readings of LUT_DATA alone, by the word and the address the log last
    wrote: all 32,768 cells before the frames were read, and all again after them. The two must be the same, and CHECK
    at every address must be what those cells give.
  * Which member that is, is asked of the family: the cells must be those of one member, at every one of them. It is
    then held to the member the run was planned for. The name of a file of a bitstream is not evidence of anything.
  * The design was given nothing to write but the word and the address. The counter went on over the frames.
  * Both lists and the word of what the run may write are held to the plan of that member and share.

There is no finding in a run: one member alone says nothing of which bit is a cell. What the frames held is taken from
the stored result by `frames`, for the program that puts the members side by side (s5_decode.py).

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s5_states as st  # noqa: E402
from s2_3_judge import CTL0_BITS, ERR_MASK, FIXED, FRAME, HDR0, PCFG_DONE, PL_BASE, PL_CODES, REC, RESULT_MAX_WORDS, STAGE  # noqa: E402,F401

HDR = HDR0 + FIXED + 2 * (1 + 2 * (st.WORDS * (2 + 2 * st.DEPTH) + st.DEPTH) + 2)     # every run has the same accesses, so one layout
MAX_RECORDS = 4 + s2_3_judge.LIST_MAX                  # one state: the reads of a list, and the four records around them
REGISTERS = ("ID", "WORD", "COUNT", "LUT_ADDR", "LUT_DATA", "CHECK")


def member_of(cells: list[int]) -> str | None:
    """Which member of the family holds these 512 words; None if no one does."""
    return next((m for m in st.MEMBERS if list(st.contents(m)) == cells), None)


def design_side(c: dict) -> dict:
    """The rest of the judging, given what the stage's judge found (s2_3_judge.judge, `rest`)."""
    out, known, par, log, cuts, recs = c["out"], c["known"], c["par"], c["log"], c["cuts"], c["recs"]
    status, anomalies, plb, reads, entries = c["status"], c["anomalies"], c["plb"], c["reads"], c["entries"]
    passes_made, n_states, n_list = c["passes_made"], c["n_states"], c["n_list"]
    bad = out["problems"].append

    # ---- what the design said of itself, from the log and only as far as it goes
    pl: dict = {"accesses": len(log), "code": f"{plb[2]:#x}", "says": PL_CODES.get(plb[2], "unknown"), "member": None}
    if log:
        pl["id"] = f"{log[0][1]:#010x}"
    reg = None
    try:
        reg = st9.registers(known)
        for name in REGISTERS:
            reg[name]
    except (KeyError, TypeError, ValueError) as e:
        reg = None
        bad(f"the design's registers were not given: what the log says of them cannot be read ({type(e).__name__}: {e})")
    if n_states != 1:
        bad(f"the run has {n_states} states; a run of these steps has one")
    held = None                                             # the 512 words, once they were read whole before the frames and after them
    if reg is not None and n_states == 1 and passes_made == 1:
        word = address = None
        sides: list[list[int] | None] = []
        counts: list[list[int]] = [[], []]
        for side, (b, e) in enumerate((cuts[0], cuts[1])):
            luts, seen, checks = [0] * st.LUTS, set(), {}
            for at in range(b, e):
                where, value = log[at]
                addr, write = where & ~3, bool(where & 1)
                if write and addr == reg["WORD"]:
                    word = value
                elif write and addr == reg["LUT_ADDR"]:
                    address = value
                elif write:
                    bad(f"PL access {at}: a write to {addr:#010x}: the design has nothing there that a run of these steps writes")
                elif addr == reg["WORD"]:
                    if value != word:
                        bad(f"PL access {at}: the word register read {value:#x}; by the log it was last written {word if word is None else hex(word)}")
                elif addr == reg["COUNT"]:
                    counts[side].append(value)
                elif addr in (reg["LUT_DATA"], reg["CHECK"]):
                    if word is None or address is None or not 0 <= word < st.WORDS or not 0 <= address < st.DEPTH:
                        bad(f"PL access {at}: the LUTs were read at no word or address the log has written")
                    elif addr == reg["CHECK"]:
                        checks.setdefault(address, set()).add(value)
                    elif (word, address) in seen:
                        bad(f"PL access {at}: word {word} at address {address} is read a second time in one pass")
                    else:
                        seen.add((word, address))
                        for bit in range(st.WORD_LUTS):
                            luts[st.WORD_LUTS * word + bit] |= (value >> bit & 1) << address
                else:
                    bad(f"PL access {at}: a reading of {addr:#010x}, which no run of these steps makes")
            name = ("before", "after")[side]
            if len(seen) != st.WORDS * st.DEPTH:
                bad(f"{name} the frames the design read out {len(seen)} of its {st.WORDS * st.DEPTH} words"); sides.append(None); continue
            wrong = [a for a in range(st.DEPTH) if checks.get(a) != {st.check_of(tuple(luts), a)}]
            if wrong:
                bad(f"{name} the frames CHECK is not what the cells read out give, or was not read, at {len(wrong)} address(es), the first {wrong[0]}")
            sides.append(luts)
        if not counts[0] or not counts[1]:
            bad("the counter was not read before the frames and after them")
        else:
            pl["counter"] = [f"{counts[0][-1]:#010x}", f"{counts[1][0]:#010x}"]
            if counts[0][-1] == counts[1][0]:
                bad(f"the counter read {counts[0][-1]:#010x} before the frames and after them: the design's clock did not go on")
        if None not in sides:
            turned = [n for n in range(st.CELLS) if (sides[0][n // st.DEPTH] ^ sides[1][n // st.DEPTH]) >> n % st.DEPTH & 1]
            if turned:
                bad(f"{len(turned)} cell(s) read otherwise after the frames than before them, the first cell {turned[0]}")
            else:
                held = sides[0]
                pl["member"] = member_of(held)
                if pl["member"] is None:
                    bad("what the LUTs hold is no member of the family")
    out["pl"] = pl

    # ---- CTL0: the same before and after
    ctl0_seen = c["ctl0_seen"]
    ctl0: dict = {"values": {f"{v:#010x}": where for v, where in sorted(ctl0_seen.items())}}
    if len(ctl0_seen) != 1:
        bad("CTL0 does not have one value before and after: " + (", ".join(f"{v:#010x} in record(s) {where}" for v, where in sorted(ctl0_seen.items())) or "it was not read"))
    else:
        v = next(iter(ctl0_seen))
        ctl0["value"] = f"{v:#010x}"
        ctl0["bits_set"] = [f"{b} {CTL0_BITS.get(b, 'not in table 5-27')}" for b in range(31, -1, -1) if v >> b & 1]
    out["registers"] = {"CTL0": ctl0}

    # ---- which run this is: by what the LUTs hold and what was read, and both lists held to what the plan makes for it
    run: dict = {"member": pl["member"], "kind": None, "share": None}
    whole = status == 1 and passes_made == 1 and len(recs) == 4 + n_states * n_list and all(r["code"] == 0 for r in recs)
    if whole and pl["member"] is not None:
        member = pl["member"]
        run["kind"] = st.kind_of(member)
        if not known or "census" not in known:
            bad("the census was not given: the lists cannot be held to the plan of the run")
        elif known.get("member") != member:
            bad(f"the LUTs hold the member {member}; the run was planned for {known.get('member')}")
        else:
            try:
                if run["kind"] == st.WHOLE:                  # which share: the one whose reads these are
                    every = st.shares(known["census"], known)
                    run["share"] = every.index(reads) if reads in every else None
                    if run["share"] is None:
                        raise ValueError("the list of reads is no share of the census's addresses of block type 0")
                p = st.plan(run["kind"], run["share"], known, known["census"], known.get("candidates"))
            except (ValueError, KeyError) as e:
                p = None
                bad(f"no plan can be made for the run: {e}")
            if p is not None:
                if reads != p["reads"]:
                    bad("the list of reads is not the one the plan makes for this run")
                if entries != [(kind, addr - PL_BASE if kind != st.A_MARK else 0, value) for kind, addr, value in p["entries"]]:
                    bad("the list of accesses is not the one the plan makes for this run")
                if par[19] != p["may_write"]:
                    bad(f"the run's word of what it may write is {par[19]:#010x}; the plan's lists write {p['may_write']:#010x}")
    out["run"] = run
    out["frames_read"] = sum(n for _, n in reads) if whole else 0

    if status != 1:
        bad(f"the run did not complete: status {status:#x}" + (f" ({PL_CODES[status & 0xFF]})" if status & 0xF00 == 0xA00 and status & 0xFF in PL_CODES else ""))
    if anomalies:
        bad(f"{anomalies} anomalous read(s)")
    out["verdict"] = "PASS" if not out["problems"] else "FAIL"
    return out


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    """`planned`: the 32 words of the parameter block, after them the words of the list of reads, after them the words
    of the list of accesses. `known`: the facts of the family, under "member" the member the run was planned for, under
    "census" the census and, for a run over the candidates, under "candidates" what S5.1 found."""
    return s2_3_judge.judge(words, known, planned, rest=design_side)


def frames(words: list[int]) -> dict[int, list[int]]:
    """The frames a run that passed delivered, by address, from the raw words of its result: the reads of its list, in
    order. What is not a result with one state's reads whole is refused."""
    if len(words) < 64:
        raise ValueError("not the result of a run: it has no header and no parameters")
    par = words[32:64]
    hdr, n_list = s2_3_judge.hdr_words(par), par[16]
    if par[7] != 1 or words[2] != 1 or words[3] != 4 + n_list or len(words) != hdr + words[3] * REC:
        raise ValueError("not the result of a run of one state that went through")
    out: dict[int, list[int]] = {}
    for k in range(n_list):
        r = words[hdr + (2 + k) * REC: hdr + (3 + k) * REC]
        far, n = r[0], r[14]
        if r[1] != 0 or r[2] != 0 or r[15] != k or not 1 <= n <= s2_3_judge.MAX_READ_FRAMES:
            raise ValueError(f"record {2 + k} is not read {k} of the list, whole")
        for j in range(n):
            if far + j in out:
                raise ValueError(f"{far + j:#010x} is delivered twice")
            at = s2_3_judge.DATA + FRAME * (j + 1)
            out[far + j] = r[at:at + FRAME]
    return out


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4) or argv[2] not in st.MEMBERS or not all(x.isdigit() for x in argv[3:]):
        print(__doc__); return 2
    import s1a_run
    stage = st.set_of(argv[2])
    try:
        exp = s1a_run.with_plan(stage, json.loads(s1a_run.STAGES[stage]["expected"].read_text()), int(argv[3]) if len(argv) == 4 else None)
    except ValueError as e:
        print(f"no plan for that run: {e}"); return 2
    words = s2_3_judge.load(Path(argv[1]))
    if words is None:
        print("the result is not a whole number of words"); return 2
    verdict = judge(words, s1a_run.known_for(stage), s1a_run.planned_words(exp))
    print(json.dumps(verdict, indent=1))
    return 0 if verdict["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
