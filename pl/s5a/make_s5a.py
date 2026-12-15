#!/usr/bin/env python3
"""The probe design s5a: its sites, the members of its family, and the files that follow from them — docs/s5_plan.md,
sections 4 and 11.

    make_s5a.py            write s5a.xdc, placed.tcl, members.tcl and design.json beside this file (they are kept in git;
                           a test holds them to what this makes)

The sites (section 4): site i of 128 lies in the (i mod 23)-th of the columns of SLICEL sites numbered 10 or above, in
row (7 + 37 i) mod 100. LUT k of a site is on its position A, B, C, D for k = 0 to 3. Nothing here says where a site
lies in configuration memory.

The cells: cell n = 256 site + 64 k + address, 0 to 32767; LUT number 4 site + k.

The members — one placed and routed design, with other contents in the 512 LUTs and nothing else changed:

    zero, one      every cell 0, every cell 1
    d0 ... d14     in d<j> a cell holds binary digit j of its number
    w1 ... w16     in w<m> LUT number l holds the word of the number 512 m + l, by the arithmetic of s2b (`init_of`)

A word is 64 bits, bit a the content of address a."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLUMNS = (11, 13, 14, 15, 17, 18, 19, 21, 22, 23, 25, 26, 27, 29, 31, 33, 35, 36, 37, 39, 40, 41, 43)
SITES, LUTS, CELLS = 128, 4, 64
DIGITS, WORDS = 15, 16
POSITIONS = ("A6LUT", "B6LUT", "C6LUT", "D6LUT")
PINS = tuple((f"I{i}", f"A{i + 1}") for i in range(6))
M64 = (1 << 64) - 1


def sites() -> list[str]:
    return [f"SLICE_X{COLUMNS[i % len(COLUMNS)]}Y{(7 + 37 * i) % 100}" for i in range(SITES)]


def init_of(n: int) -> int:
    x = (0x9E3779B97F4A7C15 * n) & M64
    x ^= x >> 29
    x = (x * 0xBF58476D1CE4E5B9) & M64
    x ^= x >> 32
    return x


def members() -> list[str]:
    return ["zero", "one"] + [f"d{j}" for j in range(DIGITS)] + [f"w{m}" for m in range(1, WORDS + 1)]


def word(member: str, lut: int) -> int:
    """The 64 bits LUT number `lut` (4 site + k) holds in a member."""
    if member not in members() or not 0 <= lut < SITES * LUTS:
        raise ValueError(f"no such member or LUT: {member}, {lut}")
    if member in ("zero", "one"):
        return M64 if member == "one" else 0
    if member[0] == "w":
        return init_of(SITES * LUTS * int(member[1:]) + lut)
    return sum((((CELLS * lut + a) >> int(member[1:])) & 1) << a for a in range(CELLS))


def cell(site: int, k: int) -> str:
    return f"regs/at[{site}].lut{k}"


def xdc() -> str:
    pins = " ".join(f"{i}:{a}" for i, a in PINS)
    lines = ["# zynq-selfmap probe design s5a — constraints. docs/s5_plan.md, sections 4 and 11. Written by make_s5a.py.",
             "#",
             "# The clock: as s2a's.",
             "create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]",
             "",
             "# The probe LUTs: four on each of 128 SLICEL sites, each on a position of its own, its inputs locked to the pins —",
             "# left free, Vivado may exchange inputs and change the content to match. The position before the site (s2a.xdc)."]
    for s, site in enumerate(sites()):
        for k in range(LUTS):
            c = f"[get_cells {{{cell(s, k)}}}]"
            lines += [f"set_property BEL {POSITIONS[k]} {c}", f"set_property LOC {site} {c}", f"set_property LOCK_PINS {{{pins}}} {c}"]
    return "\n".join(lines) + "\n"


def placed() -> str:
    lines = ["# zynq-selfmap probe design s5a — cell -> {site, LUT position}, by LUT number, for build_s5a.tcl. Written by make_s5a.py.", "set placed {"]
    for s, site in enumerate(sites()):
        lines.append("    " + "  ".join(f"{{{cell(s, k)}}} {{{site} {POSITIONS[k]}}}" for k in range(LUTS)))
    return "\n".join(lines + ["}", "set pins {" + " ".join(f"{i} {a}" for i, a in PINS) + "}"]) + "\n"


def members_tcl() -> str:
    lines = ["# zynq-selfmap probe design s5a — member -> the words of its 512 LUTs, by LUT number, for build_s5a.tcl. Written by make_s5a.py.",
             "set members {"]
    for m in members():
        lines.append(f"    {m} {{")
        for at in range(0, SITES * LUTS, 8):
            lines.append("        " + " ".join(f"{word(m, lut):016X}" for lut in range(at, at + 8)))
        lines.append("    }")
    return "\n".join(lines + ["}"]) + "\n"


def design() -> dict:
    return {
        "schema": "probe_design", "schema_version": 1, "name": "s5a",
        "what": "the probe design of S5 (docs/s5_plan.md, sections 4 and 11): ordinary LUTs at 128 SLICEL sites, read by the design itself through "
                "eight registers on M_AXI_GP0; a family of members that differ in what the LUTs hold",
        "base": "0x40000000", "id": "0x53354131",
        "registers": {
            "ID": {"offset": "0x00", "read": "the fixed word", "write": "ignored"},
            "WORD": {"offset": "0x04", "read": "the number of a word, four bits", "write": "which 32 LUTs a read of LUT_DATA answers for: LUT number 32 x WORD + bit"},
            "COUNT": {"offset": "0x08", "read": "a counter of FCLK0, free running", "write": "ignored"},
            "LUT_ADDR": {"offset": "0x0c", "read": "the address, six bits", "write": "the address of every LUT: bit i is the input I<i>, on the pin A<i+1>"},
            "LUT_DATA": {"offset": "0x10", "read": "the outputs at that address of the 32 LUTs WORD names", "write": "ignored"},
            "NONE": {"offset": "0x14", "read": "zero", "write": "ignored"},
            "CHECK": {"offset": "0x18", "read": "at that address, over all 512 LUTs: bit 0 — one gives a one; bit 1 — every one does; bit 2 — the parity", "write": "ignored"},
            "NONE2": {"offset": "0x1c", "read": "zero", "write": "ignored"}},
        "lut": {
            "primitive": "LUT6", "cells": CELLS, "luts_a_site": LUTS, "pins": dict(PINS),
            "cell_number": "256 site + 64 k + address; LUT number 4 site + k",
            "sites": [{"site": s, "name": name, "cells": [cell(s, k) for k in range(LUTS)], "positions": list(POSITIONS)} for s, name in enumerate(sites())]},
        "members": {
            "names": members(),
            "rule": {"zero": "every cell 0", "one": "every cell 1", "d<j>": "binary digit j of the cell's number",
                     "w<m>": "LUT number l holds init_of(512 m + l) of pl/s5a/make_s5a.py, bit a the content of address a"},
            "routed_with": "w16", "words_file": "pl/s5a/members.tcl", "words_sha256": hashlib.sha256(members_tcl().encode()).hexdigest()},
        "sites_chosen": "site i in the (i mod 23)-th of the columns of SLICEL sites numbered 10 or above, at row (7 + 37 i) mod 100: a rule fixed in "
                        "docs/s5_plan.md, section 4, before anything was built",
        "clock": {"source": "FCLK0 as the boot loader leaves it (50 MHz on 17A6), through a BUFG", "constrained_period_ns": 10.0}}


def main() -> int:
    for name, text in (("s5a.xdc", xdc()), ("placed.tcl", placed()), ("members.tcl", members_tcl()), ("design.json", json.dumps(design(), indent=1) + "\n")):
        (HERE / name).write_text(text)
    print(f"{len(set(sites()))} sites, {SITES * LUTS} LUTs, {SITES * LUTS * CELLS} cells, {len(members())} members")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
