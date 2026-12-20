#!/usr/bin/env python3
"""The probe design s5b: its sites, its nets, the members of its family, and the files that follow from them —
docs/s5_plan.md, section 21.

    make_s5b.py            write s5b.xdc, placed.tcl, members.tcl, s5b_luts.v, s5b_nets.vh, design.json and nets.json
                           beside this file (they are kept in git; a test holds them to what this makes)

The sites: sixteen of the sites of s5a, the sites 5k and 5k + 46 of its rule for k from 0 to 7 — two neighbours in each
of eight columns. Site 2k of this design is site 5k of s5a, site 2k + 1 is site 5k + 46. LUT j of a site is on its
position A, B, C, D for j = 0 to 3; LUT number 4 site + j, 0 to 63. Nothing here says where a site lies in
configuration memory.

The nets: every one of the six inputs of every LUT hangs on a bit of the address register or on the output of another
of the 64 LUTs, and no net goes round. Which, is made here by a fixed arithmetic from one seed (`nets`), and written to
nets.json. **That file is the design's own word about itself. No program that finds the graph on the board reads it**
(docs/s5_plan.md, section 21); it is read by the build script, by the bench, and by the program that compares.

The members — one placed and routed design, with other contents in the 64 LUTs and nothing else changed:

    p0 ... p5      in p<j> every LUT holds binary digit j of the address: it gives what stands at its input I<j>

The design is routed with a word of its own in every LUT (`routed_word`), which is no member.

A word is 64 bits, bit a the content of address a."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLUMNS = (11, 13, 14, 15, 17, 18, 19, 21, 22, 23, 25, 26, 27, 29, 31, 33, 35, 36, 37, 39, 40, 41, 43)   # as pl/s5a/make_s5a.py has them
PAIRS, SITES, LUTS, CELLS, INPUTS = 8, 16, 4, 64, 6
N = SITES * LUTS
POSITIONS = ("A6LUT", "B6LUT", "C6LUT", "D6LUT")
PINS = tuple((f"I{i}", f"A{i + 1}") for i in range(INPUTS))
MEMBERS = tuple(f"p{j}" for j in range(INPUTS))
M64 = (1 << 64) - 1
FIRST = 1 << 20                                    # the number of the word LUT 0 is routed with
SEED = 2                                           # the first from 1 on from which the rule below can be carried out
# what the nets are to have (section 21): how many loads the nets of several loads have; how many of each other kind
SEVERAL = (16, 8, 8, 4, 4, 4, 2, 2, 2)
THREES, ROWS_OF_THREE, THREE_ON_ONE, TWO_PINS, ONE_LOAD_OF_A_KIND, TURNED_ROUND = 2, 3, 2, 3, 3, 8
ONE_LOAD = ("within the site", "to the neighbour site", "to another column of the same half", "to the other half")


def s5a_site(site: int) -> int:
    """Which site of s5a site `site` of this design is."""
    return 5 * (site // 2) + 46 * (site % 2)


def sites() -> list[str]:
    return [f"SLICE_X{COLUMNS[i % len(COLUMNS)]}Y{(7 + 37 * i) % 100}" for i in map(s5a_site, range(SITES))]


def init_of(n: int) -> int:
    x = (0x9E3779B97F4A7C15 * n) & M64
    x ^= x >> 29
    x = (x * 0xBF58476D1CE4E5B9) & M64
    x ^= x >> 32
    return x


def routed_word(lut: int) -> int:
    return init_of(FIRST + lut)


def word(member: str, lut: int) -> int:
    """The 64 bits LUT number `lut` holds in a member: the same in every LUT."""
    if member not in MEMBERS or not 0 <= lut < N:
        raise ValueError(f"no such member or LUT: {member}, {lut}")
    return sum(((a >> int(member[1:])) & 1) << a for a in range(CELLS))


def cell(lut: int) -> str:
    return f"regs/luts/lut{lut}"


class NoSuchNets(ValueError):
    """The rule cannot be carried out from this seed."""


def nets(seed: int = SEED) -> dict:
    """What every input of every LUT hangs on, and of which kind each net is.

    The LUTs are put in an order by the seed, and a LUT is fed only by LUTs before it in that order: so no net goes
    round. Then the kinds of section 21 are laid down one after the other, the most demanding first, each choice made
    by the next number of one sequence; a LUT is the source of one kind only, but for the rows and the threes, where
    the second LUT is a load and a source. What is not given to a LUT hangs on the address register: input I<j> on
    bit j, or — at TURNED_ROUND LUTs — on bit (j + r) mod 6 for an r from 1 to 5."""
    names = sites()
    rows = [int(n.split("Y")[1]) for n in names]
    count = [0]

    def pick(n: int) -> int:
        if n <= 0:
            raise NoSuchNets("nothing to choose from")
        count[0] += 1
        return init_of((seed << 32) + count[0]) % n

    order = sorted(range(N), key=lambda l: init_of((seed << 32) + (1 << 31) + l))
    rank = {l: i for i, l in enumerate(order)}
    on: dict[tuple[int, int], int] = {}                 # (LUT, input) -> the LUT that feeds it
    sources: set[int] = set()
    kinds: dict[str, list] = {}

    def free(y: int) -> list[int]:
        return [j for j in range(INPUTS) if (y, j) not in on]

    def join(x: int, y: int, j: int | None = None) -> int:
        if rank[x] >= rank[y] or not free(y) or (j is not None and j not in free(y)):
            raise NoSuchNets(f"LUT {x} cannot feed LUT {y}")
        j = free(y)[pick(len(free(y)))] if j is None else j
        on[y, j] = x
        return j

    def how(x: int, y: int) -> str:
        if x // LUTS == y // LUTS:
            return ONE_LOAD[0]
        if x // (2 * LUTS) == y // (2 * LUTS):
            return ONE_LOAD[1]
        return ONE_LOAD[2] if (rows[x // LUTS] >= 50) == (rows[y // LUTS] >= 50) else ONE_LOAD[3]

    def a_source(after: int = -1, loads: int = 1) -> int:
        """A LUT that is no source yet, behind `after` in the order, with at least `loads` LUTs behind it that have an input left."""
        can = [x for x in order if x not in sources and rank[x] > after and sum(1 for y in order[rank[x] + 1:] if free(y)) >= loads]
        x = can[pick(len(can))]
        sources.add(x)
        return x

    def a_load(x: int, but: tuple[int, ...] = (), inputs: int = 1, which=None) -> int:
        can = [y for y in order[rank[x] + 1:] if y not in but and len(free(y)) >= inputs and (which is None or which(y))]
        return can[pick(len(can))]

    for n in SEVERAL:                                   # nets of several loads, in more than one column
        x = a_source(loads=n)
        loads: list[int] = []
        for _ in range(n):
            loads.append(a_load(x, tuple(loads)))
        if len({y // (2 * LUTS) for y in loads}) < 2:
            raise NoSuchNets(f"the {n} loads of LUT {x} lie in one column")
        kinds.setdefault(f"{n} loads", []).append([x, [[y, join(x, y)] for y in loads]])
    for _ in range(THREES):                             # x feeds y and z, and y feeds z
        x = a_source(loads=2)
        y = a_load(x, which=lambda y: y not in sources and rank[y] < N - 1)
        sources.add(y)
        z = a_load(y, inputs=2)
        kinds.setdefault("three LUTs, the first feeding the second and the third, the second the third", []).append(
            [[x, y, join(x, y)], [x, z, join(x, z)], [y, z, join(y, z)]])
    for same in (True, False):                          # x feeds y, y feeds z: through the same input number, and through another
        for _ in range(ROWS_OF_THREE):
            x = a_source(loads=2)
            y = a_load(x, which=lambda y: y not in sources and rank[y] < N - 1)
            sources.add(y)
            j = join(x, y)
            z = a_load(y, which=lambda z: (j in free(z)) if same else bool(set(free(z)) - {j}))
            i = join(y, z, j) if same else join(y, z, [i for i in free(z) if i != j][pick(len(free(z)) - (j in free(z)))])
            kinds.setdefault("a row of three through the same input number" if same else "a row of three through different input numbers", []).append(
                [[x, y, j], [y, z, i]])
    for _ in range(THREE_ON_ONE):                       # three inputs of one LUT on three LUTs
        first = a_source()
        y = a_load(first, inputs=3)
        three = [first]
        for _ in range(2):
            can = [x for x in order[:rank[y]] if x not in sources]
            x = can[pick(len(can))]
            sources.add(x)
            three.append(x)
        kinds.setdefault("three inputs of one LUT on three LUTs", []).append([[x, y, join(x, y)] for x in three])
    for _ in range(TWO_PINS):                           # one net on two inputs of one LUT
        x = a_source()
        y = a_load(x, inputs=2)
        kinds.setdefault("one net on two inputs of one LUT", []).append([x, y, sorted([join(x, y), join(x, y)])])
    for kind in ONE_LOAD:                               # nets of one load, by where the load lies
        for _ in range(ONE_LOAD_OF_A_KIND):
            can = [(x, y) for x in order if x not in sources for y in order[rank[x] + 1:] if free(y) and how(x, y) == kind]
            x, y = can[pick(len(can))]
            sources.add(x)
            kinds.setdefault(f"one load, {kind}", []).append([x, y, join(x, y)])

    turned = {}
    while len(turned) < TURNED_ROUND:                   # inputs on a bit of the register that is not of their own number
        y = pick(N)
        if y not in turned and len(free(y)) >= 2:
            turned[y] = 1 + pick(INPUTS - 1)
    kinds["inputs on another bit of the register"] = [[y, r] for y, r in sorted(turned.items())]
    pins = [[{"lut": on[y, j]} if (y, j) in on else {"register": (j + turned.get(y, 0)) % INPUTS} for j in range(INPUTS)] for y in range(N)]
    nothing = [x for x in range(N) if x not in set(on.values())]
    kinds["feeds nothing"] = nothing
    if sources != set(on.values()) or {x // (2 * LUTS) for x in nothing} != set(range(PAIRS)):
        raise NoSuchNets("a pair of sites has no LUT that feeds nothing")
    return {"schema": "probe_design_nets", "schema_version": 1, "name": "s5b", "seed": seed,
            "what": "what every input of every probe LUT of s5b hangs on (docs/s5_plan.md, section 21): a bit of the address register, or the output of "
                    "another probe LUT. The design's own word; no program that finds the graph on the board reads it",
            "order": order, "pins": pins, "edges": len(on), "kinds": kinds}


def values(pins: list, words, address: int) -> list[int]:
    """What the 64 LUTs give with the register at `address`: a LUT after all the LUTs that feed it. Nets that go round
    have no such order, and are refused."""
    out: dict[int, int] = {}
    while len(out) < len(pins):
        ready = [y for y in range(len(pins)) if y not in out and all(p["lut"] in out for p in pins[y] if "lut" in p)]
        if not ready:
            raise ValueError("the nets go round")
        for y in ready:
            out[y] = words[y] >> sum((out[p["lut"]] if "lut" in p else address >> p["register"] & 1) << j for j, p in enumerate(pins[y])) & 1
    return [out[y] for y in range(len(pins))]


def xdc() -> str:
    pins = " ".join(f"{i}:{a}" for i, a in PINS)
    lines = ["# zynq-selfmap probe design s5b — constraints. docs/s5_plan.md, section 21. Written by make_s5b.py.",
             "#",
             "# The clock: as s2a's.",
             "create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]",
             "",
             "# A LUT may be fed through several others, across the device. The register file answers no read before four edges",
             "# have gone by since a write (s5b_regs.v), so what is read was taken three periods or more after the address was",
             "# written: the way from the address register through the LUTs to the registers that take what they give has two.",
             "set_multicycle_path 2 -setup -from [get_cells {regs/lut_addr_reg[*]}] -to [get_cells {regs/data_r_reg[*] regs/one_r_reg}]",
             "set_multicycle_path 1 -hold -from [get_cells {regs/lut_addr_reg[*]}] -to [get_cells {regs/data_r_reg[*] regs/one_r_reg}]",
             "",
             "# The probe LUTs: four on each of 16 SLICEL sites, each on a position of its own, its inputs locked to the pins —",
             "# left free, Vivado may exchange inputs and change the content to match. The position before the site (s2a.xdc)."]
    for lut in range(N):
        c = f"[get_cells {{{cell(lut)}}}]"
        lines += [f"set_property BEL {POSITIONS[lut % LUTS]} {c}", f"set_property LOC {sites()[lut // LUTS]} {c}", f"set_property LOCK_PINS {{{pins}}} {c}"]
    return "\n".join(lines) + "\n"


def placed(net: dict) -> str:
    lines = ["# zynq-selfmap probe design s5b — cell -> {site, LUT position}, by LUT number, and what each input of each LUT hangs on, for build_s5b.tcl.",
             "# Written by make_s5b.py.", "set placed {"]
    for s, site in enumerate(sites()):
        lines.append("    " + "  ".join(f"{{{cell(LUTS * s + k)}}} {{{site} {POSITIONS[k]}}}" for k in range(LUTS)))
    lines += ["}", "set pins {" + " ".join(f"{i} {a}" for i, a in PINS) + "}", "# for each LUT its six inputs, I0 first: r<i> a bit of the address register, l<x> the LUT of that number", "set hangs {"]
    for y in range(N):
        lines.append("    " + " ".join(f"l{p['lut']}" if "lut" in p else f"r{p['register']}" for p in net["pins"][y]))
    return "\n".join(lines + ["}"]) + "\n"


def members_tcl() -> str:
    lines = ["# zynq-selfmap probe design s5b — member -> the words of its 64 LUTs, by LUT number, for build_s5b.tcl. Written by make_s5b.py.",
             "set members {"]
    for m in MEMBERS:
        lines.append(f"    {m} {{")
        for at in range(0, N, 8):
            lines.append("        " + " ".join(f"{word(m, lut):016X}" for lut in range(at, at + 8)))
        lines.append("    }")
    return "\n".join(lines + ["}"]) + "\n"


def luts_v(net: dict) -> str:
    lines = ["// zynq-selfmap probe design s5b — the 64 LUTs and their nets. docs/s5_plan.md, section 21. Written by make_s5b.py.",
             "//",
             "// Each input of each LUT hangs on a bit of the address or on the output of another of the LUTs, as pl/s5b/nets.json",
             "// has it. What a LUT holds here is the word the design is routed with; the build script then gives the LUTs the",
             "// contents of each member.",
             "",
             "`default_nettype none",
             "",
             "module s5b_luts (",
             "    input  wire [5:0]  a,",
             f"    output wire [{N - 1}:0] o",
             ");"]
    for y in range(N):
        ins = ", ".join(f".I{j}({'o[%d]' % p['lut'] if 'lut' in p else 'a[%d]' % p['register']})" for j, p in enumerate(net["pins"][y]))
        lines.append(f"    (* DONT_TOUCH = \"yes\" *) LUT6 #(.INIT(64'h{routed_word(y):016X})) lut{y} (.O(o[{y}]), {ins});")
    return "\n".join(lines + ["endmodule", "", "`default_nettype wire"]) + "\n"


def nets_vh(net: dict) -> str:
    """For the bench: the nets as numbers, and the words the LUTs are routed with."""
    lines = ["// zynq-selfmap probe design s5b — the nets and the routed words, for the bench (tb_s5b.v). Written by make_s5b.py.",
             "// on[6 y + j]: what input I<j> of LUT y hangs on — 0 to 5 a bit of the address, 64 + x the LUT x.",
             "initial begin"]
    for y in range(N):
        lines.append("    " + " ".join(f"on[{INPUTS * y + j}] = {64 + p['lut'] if 'lut' in p else p['register']};" for j, p in enumerate(net["pins"][y]))
                     + f" holds[{y}] = 64'h{routed_word(y):016X};")
    return "\n".join(lines + ["end"]) + "\n"


def design() -> dict:
    return {
        "schema": "probe_design", "schema_version": 1, "name": "s5b",
        "what": "the probe design of S5.6 (docs/s5_plan.md, section 21): 64 ordinary LUTs at 16 of the sites of s5a, each input on a bit of the address "
                "register or on another of the LUTs, read by the design itself through eight registers on M_AXI_GP0; a family of six members that "
                "differ in what the LUTs hold. What hangs on what is not said here",
        "base": "0x40000000", "id": "0x53354231",
        "registers": {
            "ID": {"offset": "0x00", "read": "the fixed word", "write": "ignored"},
            "WORD": {"offset": "0x04", "read": "the number of a word, one bit", "write": "which 32 LUTs a read of LUT_DATA answers for: LUT number 32 x WORD + bit"},
            "COUNT": {"offset": "0x08", "read": "a counter of FCLK0, free running", "write": "ignored"},
            "LUT_ADDR": {"offset": "0x0c", "read": "the address, six bits", "write": "the six bits the inputs of the LUTs hang on, where they hang on no LUT"},
            "LUT_DATA": {"offset": "0x10", "read": "the outputs of the 32 LUTs WORD names", "write": "ignored"},
            "ONE": {"offset": "0x14", "read": "bits 5 to 0 the number of a LUT, bit 31 what that LUT gives", "write": "the number of the LUT, six bits"},
            "DNA_LOW": {"offset": "0x18", "read": "bits 31 to 0 of the 57 bits DNA_PORT gave, the first out the highest", "write": "ignored"},
            "DNA_HIGH": {"offset": "0x1c", "read": "bits 24 to 0: bits 56 to 32 of the 57; bit 31: all 57 are in", "write": "ignored"}},
        "lut": {
            "primitive": "LUT6", "cells": CELLS, "luts_a_site": LUTS, "pins": dict(PINS),
            "lut_number": "4 site + position",
            "sites": [{"site": s, "name": name, "s5a_site": s5a_site(s), "cells": [cell(LUTS * s + k) for k in range(LUTS)], "positions": list(POSITIONS)}
                      for s, name in enumerate(sites())]},
        "members": {
            "names": list(MEMBERS),
            "rule": {"p<j>": "every LUT holds binary digit j of the address: bit a of its word is bit j of a"},
            "routed_with": "a word of its own in every LUT, init_of(2^20 + l) of pl/s5b/make_s5b.py, which is no member",
            "words_file": "pl/s5b/members.tcl", "words_sha256": hashlib.sha256(members_tcl().encode()).hexdigest()},
        "sites_chosen": "site 2k is site 5k of s5a and site 2k + 1 its site 5k + 46, k from 0 to 7: two neighbours in each of eight columns "
                        "(docs/s5_plan.md, section 21), fixed before anything was built",
        "clock": {"source": "FCLK0 as the boot loader leaves it (50 MHz on 17A6), through a BUFG", "constrained_period_ns": 10.0}}


def files() -> dict[str, str]:
    net = nets()
    return {"s5b.xdc": xdc(), "placed.tcl": placed(net), "members.tcl": members_tcl(), "s5b_luts.v": luts_v(net), "s5b_nets.vh": nets_vh(net),
            "design.json": json.dumps(design(), indent=1) + "\n", "nets.json": json.dumps(net, indent=1) + "\n"}


def main() -> int:
    made = files()
    for name, text in made.items():
        (HERE / name).write_text(text)
    net = json.loads(made["nets.json"])
    print(f"{len(set(sites()))} sites, {N} LUTs, {len(MEMBERS)} members; seed {net['seed']}: {net['edges']} of {N * INPUTS} inputs hang on LUTs")
    for kind, there in net["kinds"].items():
        print(f"  {kind}: {len(there)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
