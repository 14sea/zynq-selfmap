#!/usr/bin/env python3
"""The probe design bram_a: its sites, its contents, and the files that follow from them — docs/bram_plan.md, sections 3
and 11.

    make_bram_a.py         write bram_a.xdc, placed.tcl, design.json and bram_a_bench.vh beside this file (they are kept
                           in git; a test holds them to what this makes)

The sites: every site of pl/bram_a/ramb36_sites.txt, which pl/bram_a/list_sites.tcl had Vivado write — site s is the
s-th of that list. Nothing here says where a site lies in configuration memory.

The cells and the contents. A memory is 1,024 words of 36 bits: bits 0 to 31 its data, bits 32 to 35 what the primitive
calls parity. Cell b of the word at address i of site s has the number s << 16 | i << 6 | b — 22 binary digits. The
contents, by their number k as the design's COMMAND takes it:

    0, 1          every cell 0; every cell 1                               ("zero", "one")
    2 + j         every cell holds digit j of its number, j = 0..21        ("d0" .. "d21")
    24 + m        the word at address i of site s is word_of(m, s, i)      ("w0" .. "w19"; w0 is what a memory is loaded with)

word_of is the arithmetic pl/bram_a/bram_a_regs.v has under the same name: four rounds of add, turn and fold on 36
bits. It has carries, so that no content follows from others by addition (docs/s5_plan.md, section 4, says why that
is needed)."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORDS, WIDTH, DATA = 1024, 36, 32
DIGITS, WORD_CONTENTS = 22, 20
FIRST_DIGIT, FIRST_WORD = 2, 24
CONTENTS = FIRST_WORD + WORD_CONTENTS                                 # 44
M36, M32 = (1 << 36) - 1, (1 << 32) - 1
SEED = 0x9E3779B97
ROUNDS = ((7, 11, 0x7F4A7C159), (13, 17, 0xBF58476D1), (19, 9, 0x1CE4E5B94), (5, 15, 0x94D049BB1))
BENCH_SITES = 2                                                       # the bench has this many memories, not sixty
BENCH_CONTENTS = (7, 0, 1, 9, 18, 24, 25, 43)                         # the contents the bench fills. Each is checked against the next: 7 (digit 5) and 0
                                                                      # differ in the parity bits alone; then uniform, digits of the address and the site, words
BENCH_WORDS = ((0, 0), (0, 1), (1, 513), (1, 1023), (0, 77), (1, 1022))   # (site, address) the bench reads one by one


def sites() -> list[str]:
    names = [ln.strip() for ln in (HERE / "ramb36_sites.txt").read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    if len(names) != len(set(names)) or not names:
        raise ValueError("the list of sites is empty or names a site twice")
    return names


def name_of(k: int) -> str:
    if not 0 <= k < CONTENTS:
        raise ValueError(f"there is no content {k}")
    return ("zero", "one")[k] if k < FIRST_DIGIT else f"d{k - FIRST_DIGIT}" if k < FIRST_WORD else f"w{k - FIRST_WORD}"


def number_of(name: str) -> int:
    for k in range(CONTENTS):
        if name_of(k) == name:
            return k
    raise ValueError(f"there is no content {name!r}")


def word_of(m: int, site: int, index: int) -> int:
    s = ((m << 16) | (site << 10) | index) ^ SEED
    for turn, down, k in ROUNDS:
        s = (s + (((s << turn) | (s >> (WIDTH - turn))) & M36) + k) & M36
        s ^= s >> down
    return s


def word(k: int, site: int, index: int) -> int:
    """The 36 bits at address `index` of site `site` in content k."""
    if not (0 <= site < 64 and 0 <= index < WORDS):
        raise ValueError(f"no word at site {site}, address {index}")
    if k >= FIRST_WORD:
        name_of(k)
        return word_of(k - FIRST_WORD, site, index)
    if k < FIRST_DIGIT:
        name_of(k)
        return M36 if k else 0
    j = k - FIRST_DIGIT
    if j < 6:
        return sum((b >> j & 1) << b for b in range(WIDTH))
    return M36 if ((index >> (j - 6)) if j < 16 else (site >> (j - 16))) & 1 else 0


def cell(k: int, n: int) -> int:
    """What the cell of number n holds in content k."""
    site, index, bit = n >> 16, n >> 6 & 1023, n & 63
    if bit >= WIDTH:
        raise ValueError(f"{n} is no cell's number")
    return word(k, site, index) >> bit & 1


def signature(words) -> int:
    """What SIGNATURE reads after a check that read these words, in their order."""
    s = 0
    for w in words:
        s = (((s << 5) | (s >> 27)) + (w & M32) + (w >> DATA)) & M32
    return s


def every_word(k: int, n_sites: int):
    return (word(k, s, i) for s in range(n_sites) for i in range(WORDS))


def differing(k: int, other: int, n_sites: int) -> int:
    """How many words a check against `other` finds unlike, in memories filled with k."""
    return sum(a != b for a, b in zip(every_word(k, n_sites), every_word(other, n_sites)))


def cell_name(s: int) -> str:
    return f"regs/at[{s}].there.ram"


def xdc() -> str:
    lines = ["# zynq-selfmap probe design bram_a — constraints. docs/bram_plan.md, sections 3 and 11. Written by make_bram_a.py.",
             "#",
             "# The clock: as s2a's.",
             "create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]",
             "",
             "# The block RAMs: one on every site of ramb36_sites.txt."]
    lines += [f"set_property LOC {site} [get_cells {{{cell_name(s)}}}]" for s, site in enumerate(sites())]
    return "\n".join(lines) + "\n"


def placed() -> str:
    lines = ["# zynq-selfmap probe design bram_a — cell -> site, for build_bram_a.tcl. Written by make_bram_a.py.", "set placed {"]
    lines += [f"    {{{cell_name(s)}}} {site}" for s, site in enumerate(sites())]
    return "\n".join(lines + ["}"]) + "\n"


def bench() -> str:
    n = BENCH_SITES
    lines = ["// zynq-selfmap probe design bram_a — what the bench holds the design to, for two memories. Written by make_bram_a.py",
             "// from its own arithmetic, which is not the design's text.",
             f"localparam integer N = {n}, N_FILLS = {len(BENCH_CONTENTS)}, N_ONES = {len(BENCH_WORDS)}, AS_LOADED = {BENCH_CONTENTS.index(FIRST_WORD)};",
             "reg [5:0]  fill_k   [0:N_FILLS-1];    // a content",
             "reg [31:0] fill_sig [0:N_FILLS-1];    // the signature of the memories filled with it",
             "reg [5:0]  fill_o   [0:N_FILLS-1];    // another content",
             "reg [31:0] fill_d   [0:N_FILLS-1];    // how many words differ from that one",
             "reg [5:0]  one_s    [0:N_ONES-1];     // a site",
             "reg [9:0]  one_i    [0:N_ONES-1];     // an address",
             "reg [35:0] one_w0   [0:N_ONES-1];     // the word there as loaded",
             "reg [35:0] one_w25  [0:N_ONES-1];     // and in content 25",
             "initial begin"]
    for x, k in enumerate(BENCH_CONTENTS):
        other = BENCH_CONTENTS[(x + 1) % len(BENCH_CONTENTS)]
        lines.append(f"    fill_k[{x}] = 6'd{k}; fill_sig[{x}] = 32'h{signature(every_word(k, n)):08x}; fill_o[{x}] = 6'd{other}; fill_d[{x}] = 32'd{differing(k, other, n)};")
    for x, (s, i) in enumerate(BENCH_WORDS):
        lines.append(f"    one_s[{x}] = 6'd{s}; one_i[{x}] = 10'd{i}; one_w0[{x}] = 36'h{word(24, s, i):09x}; one_w25[{x}] = 36'h{word(25, s, i):09x};")
    return "\n".join(lines + ["end"]) + "\n"


def design() -> dict:
    names = sites()
    return {
        "schema": "probe_design", "schema_version": 1, "name": "bram_a",
        "what": "the probe design of the stage BRAM (docs/bram_plan.md, sections 3 and 11): a block RAM of 36 Kb at every site the part has "
                "for one, behind eight registers on M_AXI_GP0, with a machine that fills them with a named content and checks them against one",
        "base": "0x40000000", "id": "0x42524131",
        "registers": {
            "ID": {"offset": "0x00", "read": "the fixed word", "write": "ignored"},
            "COMMAND": {"offset": "0x04",
                        "read": "bits 15..0 as last written; bit 16: the sweep is going",
                        "write": "bits 5..0 a content; bits 11..8: 1 fill every memory with it, 2 check every memory against it, 3 begin the sweep "
                                 "against it, 4 end the sweep at the end of its pass, 5 forget that an output moved; bits 14..12 what OTHER shows; "
                                 "bit 15: the clock of the memories is stopped. While a fill or a check goes on no transfer is taken"},
            "COUNT": {"offset": "0x08", "read": "a counter of FCLK0, free running", "write": "ignored"},
            "WORD": {"offset": "0x0c", "read": "as last written",
                     "write": "bits 9..0 an address, bits 21..16 a site: that word of that memory is read once"},
            "DATA": {"offset": "0x10", "read": "the 32 data bits of the word last read through WORD", "write": "ignored"},
            "PARITY": {"offset": "0x14", "read": "the 4 parity bits of that word", "write": "ignored"},
            "SIGNATURE": {"offset": "0x18", "read": "of the last check, or of the last whole pass of the sweep: over every word read, site 0 "
                                                   "address 0 first, s <- rotl(s, 5) + data + parity, from 0", "write": "ignored"},
            "OTHER": {"offset": "0x1c", "read": "by bits 14..12 of COMMAND: 0 the words that differed; 1 the whole passes of the sweep; 2 bit 0 an "
                                                "output moved while no memory was enabled, bit 1 the memories' clock is stopped, bit 2 the 57 bits "
                                                "of DNA_PORT are in; 3 bits 31..0 of those 57; 4 bits 56..32 of them", "write": "ignored"}},
        "do": {"fill": 1, "check": 2, "sweep": 3, "end": 4, "forget": 5},
        "show": {"differed": 0, "passes": 1, "state": 2, "dna_low": 3, "dna_high": 4},
        "ram": {
            "primitive": "RAMB36E1", "port": "A alone, 36 bits wide; port B is never enabled", "words": WORDS, "width": WIDTH, "data_bits": DATA,
            "cell_number": "site << 16 | address << 6 | bit: 22 binary digits",
            "contents": {name_of(k): k for k in range(CONTENTS)},
            "arithmetic": {"what": "word_of(m, site, address) of pl/bram_a/bram_a_regs.v and of pl/bram_a/make_bram_a.py: content 24 + m",
                           "seed": f"0x{SEED:09x}", "rounds": [{"turn": t, "down": d, "add": f"0x{k:09x}"} for t, d, k in ROUNDS]},
            "loaded_with": "w0, content 24, through the primitive's INIT and INITP values",
            "edges_a_word": 4,
            "sites": [{"site": s, "name": name, "cell": cell_name(s)} for s, name in enumerate(names)]},
        "sites_chosen": "every site of pl/bram_a/ramb36_sites.txt, in its order: the stage measures every block RAM of the part and no sample "
                        "(docs/bram_plan.md, section 9, point 2)",
        "clock": {"source": "FCLK0 as the boot loader leaves it (50 MHz on 17A6), through a BUFG; the memories through a BUFGCE of their own",
                  "constrained_period_ns": 10.0}}


def main() -> int:
    (HERE / "bram_a.xdc").write_text(xdc())
    (HERE / "placed.tcl").write_text(placed())
    (HERE / "design.json").write_text(json.dumps(design(), indent=1) + "\n")
    (HERE / "bram_a_bench.vh").write_text(bench())
    n = len(sites())
    print(f"{n} sites, {n * WORDS * WIDTH} cells, {CONTENTS} contents")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
