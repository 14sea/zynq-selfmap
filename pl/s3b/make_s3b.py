#!/usr/bin/env python3
"""The probe design s3b: its sites, the kind and the initial values of each, and the three files that follow from
them — docs/s3_plan.md, sections 41 to 43.

    make_s3b.py            write s3b.xdc, placed.tcl and design.json beside this file (they are kept in git; a test
                           holds them to what this makes)

The sites (section 43, point 2; section 42, point 2):

  * site 0 to 109: the SLICEM sites of s2b, in its order (pl/s2b/make_s2b.py) — the column X16, rows 0 to 99, and one
    site in each of the ten other columns of SLICEM sites numbered 10 or above, the i-th at row (7 + 37 i) mod 100;
  * site 110: SLICE_X10Y77, the next term of that rule and the one slice of s3a;
  * site 111 + s: the site of the next number of X at the row of site s. That each is a SLICEL site, and exists, is
    Vivado's to say; the build stops if one is not (pl/s3b/build_s3b.tcl).

Nothing here says where a site lies in configuration memory.

The probes: eight flip-flops a site, each on a flip-flop position of its own; probe p is position k of site s,
p = 8 s + k. The kind of a site is its number's remainder by four — FDRE, FDSE, FDCE, FDPE — and its eight initial
values are the low byte of init_of(s + 1), the arithmetic of s2b, bit k for position k; but site 110 is eight FDRE
with the initial values 0x69, as it was in s3a. pl/s3b/s3b_regs.v has the same arithmetic; a test holds the two
alike."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "s2b"))
import make_s2b  # noqa: E402

AS_S3A = 110                                           # this site is s3a's: its name, its kind, its initial values
S3A_SITE, S3A_INIT = "SLICE_X10Y77", 0x69
KINDS = ("FDRE", "FDSE", "FDCE", "FDPE")               # by the site's number, its remainder by four
POSITIONS = ("AFF", "BFF", "CFF", "DFF", "A5FF", "B5FF", "C5FF", "D5FF")   # position 0 to 7, as s3a's probes 0 to 7
CODE_BITS = 11
OPERATIONS = {"BYTE": 0, "CODE": 1, "CODE_N": 2, "INIT": 3, "DRIVE": 4}
# What PROBES reads: where each of the three lies that is made from the probes, and the two bits that stay
READ = {"any_one": 0, "every_one": 8, "parity": 16, "no_operation": 30, "differed": 31}

# The flip-flops of the design that are no probes, as the source declares them: the register file's by its
# registers and their widths, the copied front's as the build finds them. The build fails unless the built design
# has exactly these and the probes (docs/s3_plan.md, section 42, point 3).
REGS = (("s_bvalid", 1), ("s_rvalid", 1), ("s_rdata", 32), ("scratch", 32), ("count", 32), ("stop", 1), ("op", 3), ("arg", 8),
        ("load", 1), ("drive", 1), ("look", 1), ("weigh", 1), ("differs_at", 222), ("differed", 1), ("no_operation", 1), ("cap", 1), ("operations", 16), ("captures", 16))
# (name, lowest bit, highest bit; None for a register of one bit) — imported/fabricmap/carrier_axi3_lite.v, as Vivado names what it keeps of it
FRONT = (("FSM_sequential_state", 0, 2), ("arid_q", 0, 11), ("awid_q", 0, 11), ("bad", None, None), ("beats", 0, 3), ("err", None, None),
         ("fixed", None, None), ("word_addr", 2, 15), ("wr_done", None, None))


def next_x(name: str) -> str:
    x, y = map(int, re.fullmatch(r"SLICE_X(\d+)Y(\d+)", name).groups())
    return f"SLICE_X{x + 1}Y{y}"


def sites() -> list[dict]:
    """Every site: its number, its name, the kind of site it is taken for, the primitive of its eight probes, and
    their initial values (bit k for position k)."""
    slicem = make_s2b.sites() + [S3A_SITE]
    if len(slicem) != AS_S3A + 1 or len(set(slicem)) != len(slicem):
        raise ValueError("the SLICEM sites are not s2b's 110 and one more")
    names = slicem + [next_x(n) for n in slicem]
    if len(set(names)) != len(names):
        raise ValueError("a site is named twice")
    out = []
    for s, name in enumerate(names):
        init = S3A_INIT if s == AS_S3A else make_s2b.init_of(s + 1) & 0xFF
        if init in (0x00, 0xFF):
            raise ValueError(f"the eight initial values of site {s} are all alike")
        out.append({"site": s, "name": name, "kind_of_site": "SLICEM" if s < len(slicem) else "SLICEL",
                    "primitive": "FDRE" if s == AS_S3A else KINDS[s % 4], "init": init})
    return out


def cell(site: int, position: int) -> str:
    return f"regs/at[{site}].probe[{position}].is.ff"


def others() -> list[str]:
    """The flip-flops that are no probes, by the names Vivado gives them."""
    out = [f"regs/{name}_reg" + (f"[{b}]" if width > 1 else "") for name, width in REGS for b in range(width)]
    out += [f"front/{name}_reg" + ("" if low is None else f"[{b}]") for name, low, high in FRONT for b in range(low or 0, (high or 0) + 1)]
    return sorted(out)


def xdc() -> str:
    lines = ["# zynq-selfmap probe design s3b — constraints. docs/s3_plan.md, sections 41 to 43. Written by make_s3b.py.",
             "#",
             "# The clock: as s2a's.",
             "create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]",
             "",
             "# The probes: eight flip-flops on the eight flip-flop positions of each of 222 sites. The position is given",
             "# before the site, as s2a.xdc found it must be. The names of the positions are Vivado's; the build script asks",
             "# Vivado which each site has and fails unless these are they."]
    for site in sites():
        for k, position in enumerate(POSITIONS):
            lines.append(f"set_property BEL {position} [get_cells {{{cell(site['site'], k)}}}]")
            lines.append(f"set_property LOC {site['name']} [get_cells {{{cell(site['site'], k)}}}]")
    return "\n".join(lines) + "\n"


def placed() -> str:
    lines = ["# zynq-selfmap probe design s3b — for build_s3b.tcl: the sites, the probes, and the flip-flops that are no",
             "# probes. Written by make_s3b.py.",
             "# site -> the kind of site it is taken for",
             "set sites {"]
    every = sites()
    for site in every:
        lines.append(f"    {site['name']} {site['kind_of_site']}")
    lines += ["}", "# cell -> {site, position, primitive, initial value}", "set placed {"]
    for site in every:
        lines.append("    " + "  ".join(f"{{{cell(site['site'], k)}}} {{{site['name']} {position} {site['primitive']} {site['init'] >> k & 1}}}"
                                        for k, position in enumerate(POSITIONS)))
    lines += ["}", "# every other flip-flop the design has", "set others {"]
    lines += [f"    {{{name}}}" for name in others()]
    return "\n".join(lines + ["}"]) + "\n"


def design() -> dict:
    every = sites()
    return {
        "schema": "probe_design", "schema_version": 1, "name": "s3b",
        "what": "the probe design of S3.4 (docs/s3_plan.md, sections 41 to 43): eight flip-flops at each of 222 sites, of four kinds, and the "
                "capture primitive behind eight registers on M_AXI_GP0",
        "base": "0x40000000", "id": "0x53334231",
        "registers": {
            "ID": {"offset": "0x00", "read": "the fixed word", "write": "ignored"},
            "SCRATCH": {"offset": "0x04", "read": "what was last written", "write": "stored"},
            "COUNT": {"offset": "0x08", "read": "a counter of FCLK0; it stands while STOP is set", "write": "ignored"},
            "STOP": {"offset": "0x0c", "read": "bit 0: whether the counter stands", "write": "bit 0: the counter stands while it is set"},
            "PROBES": {"offset": "0x10",
                       "read": "made from the probes in the clock of the read, by position k: bit k — a site holds a one there; bit 8+k — every "
                               "site holds a one there; bit 16+k — the parity of what the sites hold there. Bit 30: a word that names no "
                               "operation was written, at some time. Bit 31: after some operation a probe did not hold what it names",
                       "write": "one operation on every probe at once: bits 10..8 which, bits 7..0 its argument, bits 31..11 zero"},
            "NONE": {"offset": "0x14", "read": "zero", "write": "ignored"},
            "CAPTURE": {"offset": "0x18", "read": "zero", "write": "one pulse of one clock on the capture primitive's CAP, whatever is written"},
            "COUNTS": {"offset": "0x1c", "read": "operations made on the probes (bits 15..0) and pulses on CAP (bits 31..16) since the design was loaded",
                       "write": "ignored"}},
        "operations": {
            "written_as": "operation << 8 | argument",
            "codes": OPERATIONS,
            "BYTE": "argument b: probe k of every site takes bit k of b",
            "CODE": f"argument j (0 to {CODE_BITS - 1}): probe p takes bit j of p",
            "CODE_N": f"argument j (0 to {CODE_BITS - 1}): probe p takes the opposite of bit j of p",
            "INIT": "argument 0: every probe takes its initial value",
            "DRIVE": "argument 0: nothing is loaded; for one clock the R of every FDRE, the S of every FDSE, the CLR of every FDCE and the PRE of "
                     "every FDPE is raised",
            "anything_else": "does nothing to the probes and sets bit 30 of what PROBES reads",
            "takes": "three clocks after the one that took the write: the probes take what it names; what the eight of each site hold is held "
                     "against it, a flip-flop a site; bit 31 is set if any site's differed. No transfer is taken in those three clocks. What the "
                     "operation is, is in the design for the first two and zero in every other; the flip-flops of the sites are zero in every "
                     "clock unless a probe did not hold what it should"},
        "read_of_probes": READ,
        "probes": {
            "count": 8 * len(every), "sites": len(every), "code_bits": CODE_BITS,
            "numbered": "probe p is position k of site s, p = 8 s + k",
            "positions": list(POSITIONS),
            "kinds": "the primitive of a site's eight is by the site's number, its remainder by four: " + ", ".join(KINDS)
                     + f"; site {AS_S3A} is FDRE, as it was in s3a",
            "loaded_with": f"the eight initial values of site s are the low byte of init_of(s + 1) of pl/s3b/s3b_regs.v (the arithmetic of s2b), "
                           f"bit k for position k; site {AS_S3A} has 0x{S3A_INIT:02x}, as in s3a. No reset of the design reaches the probes and "
                           "nothing loads them but an operation: what they hold after configuration is this",
            "at": [{"site": site["site"], "name": site["name"], "kind_of_site": site["kind_of_site"], "primitive": site["primitive"],
                    "init": f"0x{site['init']:02x}", "cells": [cell(site["site"], k) for k in range(len(POSITIONS))]} for site in every],
            "placed": "each probe is constrained to a flip-flop position of its site, the position before the site (pl/s3b/s3b.xdc). The names "
                      "of the positions are Vivado's; the build script asks Vivado for the flip-flop positions of each of these sites and fails "
                      "unless they are these eight and each probe is on its own (pl/s3b/build.json). Nothing here says where a position lies "
                      "in configuration memory."},
        "other_flip_flops": {
            "what": "every flip-flop of the design that is no probe, by the name Vivado gives it; the build fails unless the built design has "
                    "exactly these and the probes (docs/s3_plan.md, section 42, point 3)",
            "cells": others()},
        "capture": {"primitive": "CAPTUREE2", "cell": "regs/capture", "oneshot": "FALSE", "clock": "FCLK0",
                    "pulse": "CAP is high for one clock: the clock after the one that took the write of CAPTURE, the same in which that write is "
                             "answered. Nothing else raises it, and no operation is in hand then."},
        "sites_chosen": "the 110 SLICEM sites of s2b (pl/s2b/make_s2b.py) and SLICE_X10Y77, the next term of its rule and the one slice of s3a; "
                        "and for each of the 111 the site of the next number of X at the same row, taken for a SLICEL site — a rule of names, "
                        "fixed in docs/s3_plan.md, sections 41 and 42, before anything was built. No site of a column numbered below 10.",
        "no_other_memory": "the design has no RAM, no shift register, no block RAM and no pin; every register is kept from becoming a shift "
                           "register. The build script fails if a primitive whose name begins RAM, SRL, FIFO or ROM exists.",
        "clock": {"source": "FCLK0 as the boot loader leaves it (50 MHz on 17A6), through a BUFG", "constrained_period_ns": 10.0}}


def main() -> int:
    (HERE / "s3b.xdc").write_text(xdc())
    (HERE / "placed.tcl").write_text(placed())
    (HERE / "design.json").write_text(json.dumps(design(), indent=1) + "\n")
    every = sites()
    print(f"{len(every)} sites, {8 * len(every)} probes, {len(others())} other flip-flops; "
          + ", ".join(f"{sum(1 for s in every if s['primitive'] == k)} {k}" for k in KINDS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
