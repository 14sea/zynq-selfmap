#!/usr/bin/env python3
"""The probe design bram_b: its sites, its contents, and the files that follow from them — docs/bram_plan.md, sections
23 and 24.

    make_bram_b.py         write bram_b.xdc, placed.tcl, design.json and bram_b_bench.vh beside this file (they are kept
                           in git; a test holds them to what this makes)

The halves: every site of pl/bram_b/ramb18_sites.txt, which pl/bram_b/list_sites.tcl had Vivado write — half h is the
h-th of that list. Nothing here says where a half lies in configuration memory, or which two halves are one site of
36 Kb.

The cells and the contents. A memory is 1,024 words of 18 bits through its port A: bits 0 to 15 its data, bits 16 and
17 what the primitive calls parity. Cell b of the word at address i of half h has the number h << 15 | i << 5 | b — 22
binary digits. The contents, by their number k as the design's COMMAND takes it:

    0, 1          every cell 0; every cell 1                               ("zero", "one")
    2 + j         every cell holds digit j of its number, j = 0..21        ("d0" .. "d21")
    24 + m        the word at address i of half h is word_of(m, h, i)      ("w0" .. "w19"; w0 is what a memory is loaded with)

word_of is the arithmetic pl/bram_b/bram_b_regs.v has under the same name: the four rounds of add, turn and fold on 36
bits that bram_a has, and the two halves of the 36 added without carry into 18.

Port B of half h has the width WIDTHS_B[h % 4] and is read only. Its words lie in the words of port A as UG473's table
of port aspect ratios says: word_b() here. The low address bits that a width does not use do not matter."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORDS, WIDTH, DATA = 1024, 18, 16
DIGITS, WORD_CONTENTS = 22, 20
BIT_DIGITS, ADDRESS_DIGITS, HALF_DIGITS = 5, 10, 7
FIRST_DIGIT, FIRST_WORD = 2, 24
CONTENTS = FIRST_WORD + WORD_CONTENTS                                 # 44
M36, M32, M18, M16 = (1 << 36) - 1, (1 << 32) - 1, (1 << 18) - 1, (1 << 16) - 1
SEED = 0x9E3779B97
ROUNDS = ((7, 11, 0x7F4A7C159), (13, 17, 0xBF58476D1), (19, 9, 0x1CE4E5B94), (5, 15, 0x94D049BB1))
WIDTHS_B = (1, 2, 4, 9)                                               # of port B, by the half's number modulo 4
LOG = 64                                                              # entries of the log
BENCH_HALVES = 4                                                      # the bench has this many memories: one of each width of port B
BENCH_DEPTH = 32                                                      # and its passes end after this many words of each, but for the one run that reads them whole
BENCH_CONTENTS = (6, 0, 1, 9, 17, 24, 25, 43)                         # the contents the bench fills. Each is checked against the next: 6 (digit 4) and 0
                                                                      # differ in the parity bits alone; then uniform, digits of the address and the half, words
BENCH_WORDS = ((0, 0), (0, 1), (1, 513), (3, 1023), (2, 29), (1, 1022))   # (half, address) the bench reads one by one through port A
BENCH_WORDS_B = ((0, 5, 0), (0, 5, 11), (1, 513, 6), (1, 513, 7), (2, 29, 9), (3, 1023, 3), (3, 1023, 12))   # (half, address, bit) through port B


def sites() -> list[str]:
    names = [ln.strip() for ln in (HERE / "ramb18_sites.txt").read_text().splitlines() if ln.strip() and not ln.startswith("#")]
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


def word_of(m: int, half: int, index: int) -> int:
    s = ((m << 17) | (half << 10) | index) ^ SEED
    for turn, down, k in ROUNDS:
        s = (s + (((s << turn) | (s >> (36 - turn))) & M36) + k) & M36
        s ^= s >> down
    return (s ^ (s >> WIDTH)) & M18


def word(k: int, half: int, index: int) -> int:
    """The 18 bits at address `index` of half `half` in content k."""
    if not (0 <= half < 128 and 0 <= index < WORDS):
        raise ValueError(f"no word at half {half}, address {index}")
    if k >= FIRST_WORD:
        name_of(k)
        return word_of(k - FIRST_WORD, half, index)
    if k < FIRST_DIGIT:
        name_of(k)
        return M18 if k else 0
    j = k - FIRST_DIGIT
    if j < BIT_DIGITS:
        return sum((b >> j & 1) << b for b in range(WIDTH))
    return M18 if ((index >> (j - BIT_DIGITS)) if j < BIT_DIGITS + ADDRESS_DIGITS else (half >> (j - BIT_DIGITS - ADDRESS_DIGITS))) & 1 else 0


def cell(k: int, n: int) -> int:
    """What the cell of number n holds in content k."""
    half, index, bit = n >> 15, n >> 5 & 1023, n & 31
    if bit >= WIDTH:
        raise ValueError(f"{n} is no cell's number")
    return word(k, half, index) >> bit & 1


def signature(words) -> int:
    """What SIGNATURE reads after a check through port A that read these words, in their order."""
    s = 0
    for w in words:
        s = (((s << 5) | (s >> 27)) + (w & M16) + (w >> DATA)) & M32
    return s


def every_word(k: int, n_halves: int, depth: int = WORDS):
    return (word(k, h, i) for h in range(n_halves) for i in range(depth))


def differing(k: int, other: int, n_halves: int, depth: int = WORDS) -> int:
    """How many words a check through port A against `other` finds unlike, in memories filled with k."""
    return sum(a != b for a, b in zip(every_word(k, n_halves, depth), every_word(other, n_halves, depth)))


def width_b(half: int) -> int:
    return WIDTHS_B[half % 4]


def word_b(w: int, bit: int, width: int) -> int:
    """The word of port B, of this width, that holds data bit `bit` of the word w of port A: its data bits, and at 9
    bits its parity bit as bit 8."""
    if width not in WIDTHS_B or not 0 <= bit < DATA:
        raise ValueError(f"no word of port B of width {width} at bit {bit}")
    if width == 9:
        return (w >> (bit & 8) & 0xFF) | (w >> (DATA + (bit >> 3)) & 1) << 8
    return w >> (bit - bit % width) & ((1 << width) - 1)


def every_word_b(k: int, n_halves: int, depth: int = WORDS):
    """The words of port B in the order a check through it reads them."""
    for h in range(n_halves):
        width = width_b(h)
        step = 8 if width == 9 else width
        for i in range(depth):
            w = word(k, h, i)
            for bit in range(0, DATA, step):
                yield word_b(w, bit, width)


def signature_b(words) -> int:
    """What SIGNATURE reads after a check through port B that read these words of port B, in their order."""
    s = 0
    for w in words:
        s = (((s << 5) | (s >> 27)) + w) & M32
    return s


def differing_b(k: int, other: int, n_halves: int, depth: int = WORDS) -> int:
    return sum(a != b for a, b in zip(every_word_b(k, n_halves, depth), every_word_b(other, n_halves, depth)))


def words_b(n_halves: int, depth: int = WORDS) -> int:
    """How many words of port B a check through it reads."""
    return sum(depth * DATA // (8 if width_b(h) == 9 else width_b(h)) for h in range(n_halves))


def cell_name(h: int) -> str:
    return f"regs/at[{h}].there.ram"


def xdc() -> str:
    lines = ["# zynq-selfmap probe design bram_b — constraints. docs/bram_plan.md, sections 23 and 24. Written by make_bram_b.py.",
             "#",
             "# The clock: as s2a's.",
             "create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]",
             "",
             "# The block RAMs: one on every site of ramb18_sites.txt."]
    lines += [f"set_property LOC {site} [get_cells {{{cell_name(h)}}}]" for h, site in enumerate(sites())]
    return "\n".join(lines) + "\n"


def placed() -> str:
    lines = ["# zynq-selfmap probe design bram_b — cell -> site and the width of its port B, for build_bram_b.tcl. Written by make_bram_b.py.", "set placed {"]
    lines += [f"    {{{cell_name(h)}}} {site} {width_b(h)}" for h, site in enumerate(sites())]
    return "\n".join(lines + ["}"]) + "\n"


def log_last(n_halves: int, depth: int) -> int:
    """The second word of the log's last entry when the sweep looks for content 25 in memories that hold content 24."""
    unlike = [(h, i) for h in range(n_halves) for i in range(depth) if word(FIRST_WORD, h, i) != word(FIRST_WORD + 1, h, i)]
    if len(unlike) <= LOG:
        raise ValueError("the bench's sweep does not find more words unlike than the log holds")
    h, i = unlike[LOG - 1]
    return 1 << 31 | h << 10 | i


def bench() -> str:
    n, deep = BENCH_HALVES, BENCH_DEPTH
    lines = ["// zynq-selfmap probe design bram_b — what the bench holds the design to, for four memories. Written by make_bram_b.py",
             "// from its own arithmetic, which is not the design's text. The passes of the bench end after DEPTH words of a memory;",
             "// the values named `whole` are of passes over all 1,024.",
             f"localparam integer N = {n}, N_FILLS = {len(BENCH_CONTENTS)}, N_ONES = {len(BENCH_WORDS)}, N_ONES_B = {len(BENCH_WORDS_B)}, "
             f"AS_LOADED = {BENCH_CONTENTS.index(FIRST_WORD)}, DEPTH = {deep}, WORDS_B = {words_b(n, deep)}, WHOLE_WORDS_B = {words_b(n)};",
             f"localparam [31:0] LOG_LAST = 32'h{log_last(n, deep):08x};      // what the log says of the last event it holds, in a sweep of content 25 over content 24",
             f"localparam [31:0] WHOLE_SIG = 32'h{signature(every_word(FIRST_WORD, n)):08x}, WHOLE_SIG_B = 32'h{signature_b(every_word_b(FIRST_WORD, n)):08x};",
             "reg [5:0]  fill_k     [0:N_FILLS-1];    // a content",
             "reg [31:0] fill_sig   [0:N_FILLS-1];    // the signature of the memories filled with it, through port A",
             "reg [31:0] fill_sig_b [0:N_FILLS-1];    // and through port B",
             "reg [5:0]  fill_o     [0:N_FILLS-1];    // another content",
             "reg [31:0] fill_d     [0:N_FILLS-1];    // how many words of port A differ from that one",
             "reg [31:0] fill_d_b   [0:N_FILLS-1];    // and how many of port B",
             "reg [6:0]  one_h      [0:N_ONES-1];     // a half",
             "reg [9:0]  one_i      [0:N_ONES-1];     // an address",
             "reg [17:0] one_w0     [0:N_ONES-1];     // the word there as loaded",
             "reg [17:0] one_w25    [0:N_ONES-1];     // and after a fill with content 25, which goes as far as the passes do",
             "reg [6:0]  oneb_h     [0:N_ONES_B-1];   // a half",
             "reg [9:0]  oneb_i     [0:N_ONES_B-1];   // an address of port A",
             "reg [3:0]  oneb_t     [0:N_ONES_B-1];   // a data bit of that word",
             "reg [8:0]  oneb_w0    [0:N_ONES_B-1];   // the word of port B that holds it, as loaded",
             "initial begin"]
    for x, k in enumerate(BENCH_CONTENTS):
        other = BENCH_CONTENTS[(x + 1) % len(BENCH_CONTENTS)]
        lines.append(f"    fill_k[{x}] = 6'd{k}; fill_sig[{x}] = 32'h{signature(every_word(k, n, deep)):08x}; fill_sig_b[{x}] = 32'h{signature_b(every_word_b(k, n, deep)):08x}; "
                     f"fill_o[{x}] = 6'd{other}; fill_d[{x}] = 32'd{differing(k, other, n, deep)}; fill_d_b[{x}] = 32'd{differing_b(k, other, n, deep)};")
    for x, (h, i) in enumerate(BENCH_WORDS):
        lines.append(f"    one_h[{x}] = 7'd{h}; one_i[{x}] = 10'd{i}; one_w0[{x}] = 18'h{word(24, h, i):05x}; one_w25[{x}] = 18'h{word(25 if i < deep else 24, h, i):05x};")
    for x, (h, i, t) in enumerate(BENCH_WORDS_B):
        lines.append(f"    oneb_h[{x}] = 7'd{h}; oneb_i[{x}] = 10'd{i}; oneb_t[{x}] = 4'd{t}; oneb_w0[{x}] = 9'h{word_b(word(24, h, i), t, width_b(h)):03x};")
    return "\n".join(lines + ["end"]) + "\n"


def design() -> dict:
    names = sites()
    return {
        "schema": "probe_design", "schema_version": 1, "name": "bram_b",
        "what": "the second probe design of the stage BRAM (docs/bram_plan.md, sections 23 and 24): a block RAM of 18 Kb at every site the part "
                "has for one, behind eight registers on M_AXI_GP0, with a machine that fills them with a named content and checks them against "
                "one through either port, a record of the outputs that moved, and a word the host can write",
        "base": "0x40000000", "id": "0x42524231",
        "registers": {
            "ID": {"offset": "0x00", "read": "the fixed word", "write": "ignored"},
            "COMMAND": {"offset": "0x04",
                        "read": "bits 15..0 as last written; bit 16: the sweep is going",
                        "write": "bits 5..0 a content, or which word OTHER shows; bits 7..6 which word of a log entry; bits 11..8: 1 fill every "
                                 "memory with the content, 2 check every memory against it through port A, 3 begin the sweep against it, 4 end the "
                                 "sweep at the end of its pass, 5 forget what moved (the record and the log are emptied), 6 check every memory "
                                 "against it through port B, 7 write the word in DATA and PARITY to the word WORD names; bits 14..12 what OTHER "
                                 "shows; bit 15: the clock of the memories is stopped. While a fill, a check or a single word goes on no transfer "
                                 "is taken"},
            "COUNT": {"offset": "0x08", "read": "a counter of FCLK0, free running", "write": "ignored"},
            "WORD": {"offset": "0x0c", "read": "as last written",
                     "write": "bits 9..0 an address, bits 22..16 a half: that word of that memory is read once through port A; with bit 31, "
                              "through port B: the word of port B that holds data bit (bits 15..12) of it"},
            "DATA": {"offset": "0x10", "read": "the data bits of the word last read through WORD: 16 of port A, or as many as port B has",
                     "write": "bits 15..0: the data bits of the word command 7 writes"},
            "PARITY": {"offset": "0x14", "read": "its parity bits: 2 of port A; 1 of port B at 9 bits, none at the other widths",
                       "write": "bits 1..0: the parity bits of the word command 7 writes"},
            "SIGNATURE": {"offset": "0x18", "read": "of the last check, or of the last whole pass of the sweep: over every word read, half 0 "
                                                   "address 0 first, s <- rotl(s, 5) + data + parity, from 0; through port B over its words, the "
                                                   "parity bit of a word of 9 as its bit 8", "write": "ignored"},
            "OTHER": {"offset": "0x1c", "read": "by bits 14..12 of COMMAND: 0 the words that differed; 1 the whole passes of the sweep; 2 bit 0 an "
                                                "output moved while no memory was enabled, bit 1 the memories' clock is stopped, bit 2 the 57 bits "
                                                "of DNA_PORT are in; 3 bits 31..0 of those 57; 4 bits 56..32 of them; 5 the record, by bits 5..0 "
                                                "of COMMAND: 0 the events, 1 to 4 a bit for each half whose port A moved, 5 to 8 the same of port "
                                                "B, 9 the entries the log holds; 6 the log: entry (bits 5..0), word (bits 7..6): 0 COUNT at the "
                                                "event, 1 bit 31 the kind (1: found unlike by the sweep), bit 30 port B moved, bit 29 port A "
                                                "moved, bits 16..10 the half, bits 9..0 the address the sweep asked, 2 bits 17..0 what port A "
                                                "showed or the word the sweep got, bits 26..18 what port B showed", "write": "ignored"}},
        "do": {"fill": 1, "check": 2, "sweep": 3, "end": 4, "forget": 5, "check_b": 6, "put": 7},
        "show": {"differed": 0, "passes": 1, "state": 2, "dna_low": 3, "dna_high": 4, "record": 5, "log": 6},
        "record": {"events": 0, "moved_a": [1, 2, 3, 4], "moved_b": [5, 6, 7, 8], "logged": 9, "log_entries": LOG,
                   "log_words": {"count": 0, "what": 1, "value": 2}},
        "ram": {
            "primitive": "RAMB18E1", "port": "A, 18 bits wide, for the machine; B, read only, of the width `width_b` names", "words": WORDS,
            "width": WIDTH, "data_bits": DATA,
            "cell_number": "half << 15 | address << 5 | bit: 22 binary digits",
            "digits": {"bit": BIT_DIGITS, "address": ADDRESS_DIGITS, "half": HALF_DIGITS},
            "contents": {name_of(k): k for k in range(CONTENTS)},
            "arithmetic": {"what": "word_of(m, half, address) of pl/bram_b/bram_b_regs.v and of pl/bram_b/make_bram_b.py: content 24 + m",
                           "seed": f"0x{SEED:09x}", "rounds": [{"turn": t, "down": d, "add": f"0x{k:09x}"} for t, d, k in ROUNDS],
                           "fold": "the low 18 bits of the 36 and the high 18, added without carry"},
            "loaded_with": "w0, content 24, through the primitive's INIT and INITP values",
            "width_b": {"by": "the half's number modulo 4", "widths": list(WIDTHS_B),
                        "rule": "the word of port B at (address, t) holds, from its bit 0 up, the data bits of the word of port A at that address "
                                "from bit t - t % width on; at 9 bits, eight data bits from bit t - t % 8 on and parity bit t / 8 (UG473, port "
                                "aspect ratios)"},
            "edges_a_word": 4,
            "halves": [{"half": h, "name": name, "cell": cell_name(h), "width_b": width_b(h)} for h, name in enumerate(names)]},
        "sites_chosen": "every site of pl/bram_b/ramb18_sites.txt, in its order: no half is left unused (docs/bram_plan.md, section 23, point 7)",
        "clock": {"source": "FCLK0 as the boot loader leaves it (50 MHz on 17A6), through a BUFG; the memories through a BUFGCE of their own",
                  "constrained_period_ns": 10.0}}


def main() -> int:
    (HERE / "bram_b.xdc").write_text(xdc())
    (HERE / "placed.tcl").write_text(placed())
    (HERE / "design.json").write_text(json.dumps(design(), indent=1) + "\n")
    (HERE / "bram_b_bench.vh").write_text(bench())
    n = len(sites())
    print(f"{n} halves, {n * WORDS * WIDTH} cells, {CONTENTS} contents, {words_b(n)} words of port B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
