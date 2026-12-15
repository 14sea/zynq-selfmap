#!/usr/bin/env python3
"""S5.1 to S5.3: the runs of the design family s5a, and both lists of a run — docs/s5_plan.md, sections 4, 5 and 11.

    s5_states.py            print what each run would be given (no board, no result)

The family has 512 ordinary LUTs at 128 sites (pl/s5a/design.json). What a LUT holds comes with the bitstream and
nothing in a run changes it: so a run is of one member, and has one state. The runs:

    whole, share 0 to 7     one share of the census's addresses of block type 0 (S2.2's shares, as they are): for the
                            members zero and one (S5.1) and w16 (S5.3)
    over the candidates     the reads that deliver the frames S5.1 found candidates in: for d0 to d14 and w1 to w15
                            (S5.2), one run each

**What holds a member.** The design reads out every one of its 32,768 cells itself, before the frames and again after
them: for each of the sixteen words of 32 LUTs and each of the 64 addresses, one reading, held to what the member has
there. CHECK, which speaks for all 512 LUTs at once, is read at every address in the pass of the first word. The
counter is read on both sides. So which member is loaded is not taken from the name of a file: 2,048 readings say it.

What a member holds is computed here from its rule (pl/s5a/design.json, "members") and not read from a file of the
build; a test holds the two alike. The prober takes all of it as a list of accesses and knows no member (stage 9).
Nothing here reads a result."""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
from s2_3_states import A_EXPECT, A_MARK, A_READ, A_WRITE, ACC_MAX, MARK_END, MARK_FRAMES, RESULT_MAX_WORDS  # noqa: E402,F401

DESIGN = ROOT / "pl" / "s5a" / "design.json"
CANDIDATES = ROOT / "evidence" / "s5_1_17A6" / "candidates.json"      # what S5.1 found, as its chain writes it
WHOLE, OVER = "whole", "over the candidates"                          # the two kinds of run
LUTS, DEPTH, WORD_LUTS = 512, 64, 32
WORDS, CELLS = LUTS // WORD_LUTS, LUTS * DEPTH                        # 16 words of outputs; 32,768 cells
DIGITS, WORD_MEMBERS = 15, 16
UNIFORM = ("zero", "one")
DIGIT = tuple(f"d{j}" for j in range(DIGITS))
HASHED = tuple(f"w{m}" for m in range(1, WORD_MEMBERS + 1))
MEMBERS = UNIFORM + DIGIT + HASHED
CONFIRMS = HASHED[-1]                                                 # read whole after the table is committed (S5.3)
READ_WHOLE = UNIFORM + (CONFIRMS,)
ALL = (1 << DEPTH) - 1


def kind_of(member: str) -> str:
    if member not in MEMBERS:
        raise ValueError(f"the family has no member {member!r}")
    return WHOLE if member in READ_WHOLE else OVER


def set_of(member: str) -> str:
    """The name of a member's set in the run script."""
    kind_of(member)
    return f"s5_{member}"


def hashed(n: int) -> int:
    """The word of number n (pl/s5a/design.json, "members")."""
    x = (0x9E3779B97F4A7C15 * n) & ALL
    x ^= x >> 29
    x = (x * 0xBF58476D1CE4E5B9) & ALL
    return x ^ (x >> 32)


@lru_cache(maxsize=None)
def contents(member: str) -> tuple[int, ...]:
    """The words of the 512 LUTs in a member, bit a the content of address a."""
    kind_of(member)
    if member in UNIFORM:
        return (ALL if member == "one" else 0,) * LUTS
    if member in HASHED:
        return tuple(hashed(LUTS * int(member[1:]) + lut) for lut in range(LUTS))
    j = int(member[1:])
    return tuple(sum(((DEPTH * lut + a) >> j & 1) << a for a in range(DEPTH)) for lut in range(LUTS))


def cell(member: str, n: int) -> int:
    """What cell n holds in a member."""
    if not 0 <= n < CELLS:
        raise ValueError(f"there is no cell {n}")
    return contents(member)[n // DEPTH] >> (n % DEPTH) & 1


def outputs(words: tuple[int, ...], word: int, address: int) -> int:
    """What LUT_DATA reads where the LUTs hold these words: bit b from LUT number 32 x word + b."""
    return sum((words[WORD_LUTS * word + b] >> address & 1) << b for b in range(WORD_LUTS))


def check_of(words: tuple[int, ...], address: int) -> int:
    """What CHECK reads: bit 0, a LUT gives a one; bit 1, every one does; bit 2, the parity."""
    ones = sum(w >> address & 1 for w in words)
    return (1 if ones else 0) | (2 if ones == len(words) else 0) | (ones & 1) << 2


def accesses(member: str, design: dict) -> list[tuple[int, int, int]]:
    """The list of accesses of a run: (kind, address, value) an entry, the marks with address 0."""
    reg, words = st9.registers(design), contents(member)
    out: list[tuple[int, int, int]] = []

    def every_cell() -> None:
        for w in range(WORDS):
            out.append((A_WRITE, reg["WORD"], w))
            out.append((A_EXPECT, reg["WORD"], w))
            for a in range(DEPTH):
                out.append((A_WRITE, reg["LUT_ADDR"], a))
                out.append((A_EXPECT, reg["LUT_DATA"], outputs(words, w, a)))
                if not w:
                    out.append((A_EXPECT, reg["CHECK"], check_of(words, a)))

    every_cell()
    out.append((A_READ, reg["COUNT"], 0))
    out.append((A_MARK, 0, MARK_FRAMES))
    out.append((A_READ, reg["COUNT"], 0))
    every_cell()
    out.append((A_MARK, 0, MARK_END))
    if len(out) > ACC_MAX:
        raise ValueError(f"{len(out)} entries; a list holds {ACC_MAX}")
    return out


def shares(census: dict, design: dict) -> list[list[tuple[int, int]]]:
    """The shares of the census's addresses of block type 0: S2.2's. A test gives its made-up device, which is small,
    fewer reads a run ("reads_a_run")."""
    return s2_2_shares.shares(census, design.get("reads_a_run", s2_2_shares.LIST_MAX))


def candidate_reads(census: dict, candidates: dict) -> list[tuple[int, int]]:
    """The reads that deliver a frame with a candidate, as the shares read their columns, in the census's order."""
    frames = {int(f, 16) for f in candidates["frames_with_candidates"]}
    if not frames:
        raise ValueError("S5.1 has no candidate: there is nothing to read the members over")
    reads = [(far, n) for col in s2_2_shares.columns(s2_2_shares.layout(census)) for far, n in s2_2_shares.reads_of(col)
             if frames & {far + j for j in range(n)}]
    if frames - {far + j for far, n in reads for j in range(n)}:
        raise ValueError("a frame with candidates is no address of block type 0 of the census")
    return reads


def plan(kind: str, share: int | None, design: dict, census: dict, candidates: dict | None = None) -> dict:
    """Everything a run is given and held to: its state, the list of accesses, the list of reads. `design`: the facts
    of the family and, under "member", the member the run is of. `candidates`: what S5.1 found, for a run over them."""
    member = design.get("member")
    if member is None:
        raise ValueError("which member of the family the run is of is not said")
    if kind != kind_of(member):
        raise ValueError(f"the member {member} is read {kind_of(member)}, not {kind}")
    if kind == WHOLE:
        every = shares(census, design)
        if share is None or not 0 <= share < len(every):
            raise ValueError(f"a run of {member} is of one share of {len(every)}: which?")
        reads = every[share]
    else:
        if share is not None:
            raise ValueError(f"{member} is read in one run")
        if candidates is None:
            raise ValueError("what S5.1 found is not given: there is nothing to read the member over")
        reads = candidate_reads(census, candidates)
    if len(reads) > s2_2_shares.LIST_MAX:
        raise ValueError(f"{len(reads)} reads; a run's list holds {s2_2_shares.LIST_MAX}")
    entries = accesses(member, design)
    log = st9.planned_log(entries, design)
    words = st9.result_words(1, len(reads), len(log))
    if words > RESULT_MAX_WORDS:
        raise ValueError(f"the result would have {words} words; its area holds {RESULT_MAX_WORDS}")
    return {"kind": kind, "share": share, "member": member, "states": [{"name": member, "kind": "member"}], "reads": reads, "entries": entries,
            "log": log, "may_write": st9.may_write(entries, design), "result_words": words}


def main() -> int:
    design, census = json.loads(DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    candidates = json.loads(CANDIDATES.read_text()) if CANDIDATES.is_file() else None
    for member in MEMBERS:
        kind = kind_of(member)
        if kind == OVER and candidates is None:
            print(f"{member}: over what S5.1 finds, and S5.1 has not been stored")
            continue
        for share in range(len(shares(census, design))) if kind == WHOLE else (None,):
            p = plan(kind, share, dict(design, member=member), census, candidates)
            print(f"{member}" + ("" if share is None else f", share {share}") + f": {len(p['entries'])} entries ({len(p['log'])} accesses), {len(p['reads'])} reads "
                  f"({p['reads'][0][0]:#010x} .. {p['reads'][-1][0] + p['reads'][-1][1] - 1:#010x}), may write {p['may_write']:#010x}, "
                  f"result {p['result_words']} words ({4 * p['result_words']} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
