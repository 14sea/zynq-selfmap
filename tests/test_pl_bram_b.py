"""The probe design bram_b (pl/bram_b), all but its simulation — docs/bram_plan.md, sections 23 to 25.

What can be held on the host without running the bench (tests/test_pl_bram_b_bench.py runs it): that the files one
program writes are what it writes; that the contents are what the plan says of them — every cell has one number, the
digits spell it, the words are bram_a's arithmetic folded and follow from one another by no addition; that the words
of port B are those the rule for widths gives; that the bench has a memory of each width and contents of every kind;
that the source loads each memory through the primitive's own values with the first of the words; that the prober's
image may write what this design needs written; that the record of the build is the record of these sources and of the
staged bitstream; and that nothing in the design's directory asks Vivado for what the closed-book rule excludes."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "host"))
import scratch_dirs  # noqa: E402
import stage_designs  # noqa: E402
from test_pl_s2a import IMPORTED, UNISIMS, sha  # noqa: E402

PLD = ROOT / "pl" / "bram_b"
GLBL = UNISIMS.parent / "glbl.v"
DESIGN = json.loads((PLD / "design.json").read_text())
BUILT = json.loads((PLD / "build.json").read_text())
REGS = (PLD / "bram_b_regs.v").read_text()
CODE = "\n".join(ln.split("//")[0] for ln in REGS.splitlines())
NAMES = [f"RAMB18_X{x}Y{y}" for x in range(3) for y in range(40)]
M36, M18 = (1 << 36) - 1, (1 << 18) - 1


def maker():
    spec = importlib.util.spec_from_file_location("make_bram_b", PLD / "make_bram_b.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def bench(regs: Path, first: bool = False, whole: bool = False) -> str:
    """What the bench prints for this register file. With `first` it ends at its first failure; with `whole` it is the
    run that reads the memories as loaded over all their words and does no more."""
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbenchbramb_"))
    c = subprocess.run(["iverilog", "-g2012", "-I", str(PLD), f"-Ptb_bram_b.WHOLE={int(whole)}", "-o", str(tmp / "b.vvp"), "-s", "tb_bram_b", "-s", "glbl", str(PLD / "tb_bram_b.v"),
                        str(regs), str(IMPORTED / "carrier_axi3_lite.v"), str(UNISIMS / "RAMB18E1.v"), str(UNISIMS / "DNA_PORT.v"), str(GLBL)], capture_output=True, text=True)
    errors = [ln for ln in (c.stdout + c.stderr).splitlines() if "Choosing typ expression" not in ln]
    if c.returncode or errors:
        return "DID NOT COMPILE: " + " | ".join(errors[:5])
    return subprocess.run(["vvp", "-n", str(tmp / "b.vvp")] + (["+first"] if first else []), capture_output=True, text=True, timeout=900).stdout


class TheBenchItself(unittest.TestCase):
    def test_the_bench_has_a_memory_of_each_width_and_contents_of_every_kind(self) -> None:
        m = maker()
        self.assertEqual((m.BENCH_HALVES, len(m.BENCH_CONTENTS), m.BENCH_DEPTH), (4, 8, 32))
        self.assertEqual([m.width_b(h) for h in range(m.BENCH_HALVES)], [1, 2, 4, 9])
        kinds = {"zero" if k == 0 else "one" if k == 1 else "bit" if k < 7 else "address" if k < 17 else "half" if k < 24 else "word" for k in m.BENCH_CONTENTS}
        self.assertEqual(kinds, {"zero", "one", "bit", "address", "half", "word"})
        self.assertIn(m.FIRST_WORD, m.BENCH_CONTENTS, "the content the memories are loaded with")
        self.assertEqual([k for k in m.BENCH_CONTENTS if 17 <= k < 24], [17], "the digit of the half that the bench's memories differ in")
        self.assertEqual([k for k in m.BENCH_CONTENTS if 7 <= k < 17], [9], "a digit of the address that the short passes reach")
        self.assertLess(1 << (9 - 7), m.BENCH_DEPTH)
        self.assertEqual(m.BENCH_CONTENTS[:2], (6, 0), "digit 4 against zero: the two differ in the parity bits alone")
        self.assertEqual({m.word(6, h, i) for h in (0, 3) for i in (0, 1023)}, {0x3_0000})
        self.assertEqual((m.differing(6, 0, 4, 32), m.differing_b(6, 0, 4, 32)), (128, 64), "and through port B the memory of 9 bits alone sees them")
        self.assertEqual({h for h, _ in m.BENCH_WORDS}, set(range(m.BENCH_HALVES)))
        self.assertTrue({0, 1023} <= {i for _, i in m.BENCH_WORDS}, "the first and the last address")
        self.assertEqual({h for h, _, _ in m.BENCH_WORDS_B}, set(range(m.BENCH_HALVES)), "a word through port B at each width")
        self.assertTrue(any(h == 3 and t >= 8 for h, _, t in m.BENCH_WORDS_B) and any(h == 3 and t < 8 for h, _, t in m.BENCH_WORDS_B), "both parity bits of a memory of 9")
        for x, k in enumerate(m.BENCH_CONTENTS):                       # no line of the header is of a content the next cannot be told from
            self.assertGreater(m.differing(k, m.BENCH_CONTENTS[(x + 1) % len(m.BENCH_CONTENTS)], m.BENCH_HALVES, m.BENCH_DEPTH), 0, k)
        self.assertEqual(m.log_last(4, 32), 1 << 31 | 1 << 10 | 31, "every word of the two contents differs there: the 64th is the last of the second memory")
        with self.assertRaisesRegex(ValueError, "does not find more words unlike than the log holds"):
            m.log_last(4, 16)


class OneRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = maker()

    def test_the_four_files_are_what_the_program_writes(self) -> None:
        m = self.m
        for name, text in (("bram_b.xdc", m.xdc()), ("placed.tcl", m.placed()), ("design.json", json.dumps(m.design(), indent=1) + "\n"), ("bram_b_bench.vh", m.bench())):
            self.assertTrue((PLD / name).read_text() == text, name)

    def test_the_sites_are_every_site_vivado_listed_three_columns_of_forty(self) -> None:
        listed = [ln for ln in (PLD / "ramb18_sites.txt").read_text().splitlines() if ln and not ln.startswith("#")]
        self.assertEqual(sorted(listed, key=lambda n: tuple(map(int, re.fullmatch(r"RAMB18_X(\d+)Y(\d+)", n).groups()))), NAMES)
        self.assertEqual(self.m.sites(), listed)
        halves = DESIGN["ram"]["halves"]
        self.assertEqual([(s["half"], s["name"], s["cell"], s["width_b"]) for s in halves], [(k, n, f"regs/at[{k}].there.ram", (1, 2, 4, 9)[k % 4]) for k, n in enumerate(listed)])
        self.assertEqual(len(listed), 120)
        script = (PLD / "list_sites.tcl").read_text()
        self.assertIn("RAMB18_X*Y*", script)
        self.assertNotRegex("\n".join(ln.split("#")[0] for ln in script.splitlines()), r"get_tiles|get_bels|get_pips|get_nodes|get_wires|TILE|GRID|RPM|write_bitstream|report_")

    def test_the_constraints_put_each_memory_on_its_site_and_nothing_else(self) -> None:
        xdc = [ln for ln in (PLD / "bram_b.xdc").read_text().splitlines() if ln and not ln.startswith("#")]
        self.assertEqual(xdc[0], "create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]")
        self.assertEqual(xdc[1:], [f"set_property LOC {s['name']} [get_cells {{{s['cell']}}}]" for s in DESIGN["ram"]["halves"]])
        placed = re.findall(r"^    \{(\S+)\} (\S+) (\d)$", (PLD / "placed.tcl").read_text(), re.M)
        self.assertEqual(placed, [(s["cell"], s["name"], str(s["width_b"])) for s in DESIGN["ram"]["halves"]])

    def test_every_cell_has_one_number_of_22_digits(self) -> None:
        m, ram = self.m, DESIGN["ram"]
        self.assertEqual((ram["words"], ram["width"], ram["data_bits"], m.DIGITS), (1024, 18, 16, 22))
        self.assertEqual(ram["digits"], {"bit": 5, "address": 10, "half": 7})
        n_halves = len(ram["halves"])
        self.assertEqual(n_halves * ram["words"] * ram["width"], 2_211_840, "as many cells as bram_a has")
        numbers = {h << 15 | i << 5 | b for h in (0, 1, 63, n_halves - 1) for i in (0, 1, 511, 1023) for b in range(18)}
        self.assertEqual(len(numbers), 4 * 4 * 18)
        self.assertLess(max(numbers), 1 << m.DIGITS)
        self.assertEqual((n_halves - 1) << 15 | 1023 << 5 | 17, max(numbers))
        for bit in (18, 31):
            with self.assertRaisesRegex(ValueError, "no cell's number"):
                m.cell(0, 5 << 15 | 7 << 5 | bit)
        for k, half, index in ((0, 128, 0), (0, 0, 1024), (44, 0, 0), (-1, 0, 0), (24, -1, 0)):
            with self.assertRaises(ValueError):
                m.word(k, half, index)

    def test_the_contents_are_the_44_of_the_plan_by_number_and_name(self) -> None:
        m = self.m
        names = ["zero", "one"] + [f"d{j}" for j in range(22)] + [f"w{j}" for j in range(20)]
        self.assertEqual(DESIGN["ram"]["contents"], {n: k for k, n in enumerate(names)})
        self.assertEqual([m.name_of(k) for k in range(m.CONTENTS)], names)
        self.assertEqual([m.number_of(n) for n in names], list(range(44)))
        for bad in (44, -1):
            with self.assertRaises(ValueError):
                m.name_of(bad)
        with self.assertRaises(ValueError):
            m.number_of("w20")
        self.assertRegex(REGS, r"N_CONTENTS = 6'd44, FIRST_DIGIT = 6'd2, FIRST_WORD = 6'd24;")

    def test_the_digits_spell_the_number_of_every_cell(self) -> None:
        m = self.m
        for n in [h << 15 | i << 5 | b for h in (0, 1, 2, 42, 85, 119) for i in (0, 1, 2, 340, 681, 1023) for b in (0, 1, 2, 8, 15, 16, 17)]:
            self.assertEqual(sum(m.cell(m.FIRST_DIGIT + j, n) << j for j in range(m.DIGITS)), n, n)
            self.assertEqual((m.cell(0, n), m.cell(1, n)), (0, 1))

    def test_the_words_are_the_arithmetic_of_bram_a_folded_and_no_sum_of_others(self) -> None:
        m = self.m
        # the arithmetic, written here again
        def again(mm: int, half: int, index: int) -> int:
            s = (mm << 17 | half << 10 | index) ^ 0x9E3779B97
            for turn, down, k in ((7, 11, 0x7F4A7C159), (13, 17, 0xBF58476D1), (19, 9, 0x1CE4E5B94), (5, 15, 0x94D049BB1)):
                s = (s + ((s << turn | s >> 36 - turn) & M36) + k) & M36
                s ^= s >> down
            return (s ^ s >> 18) & M18
        for mm, half, index in ((0, 0, 0), (0, 119, 1023), (1, 0, 0), (7, 13, 500), (19, 119, 1023), (19, 0, 1), (3, 64, 0)):
            self.assertEqual(m.word(24 + mm, half, index), again(mm, half, index))
        a = importlib.util.spec_from_file_location("make_bram_a", ROOT / "pl" / "bram_a" / "make_bram_a.py")
        older = importlib.util.module_from_spec(a); a.loader.exec_module(older)
        self.assertEqual((m.SEED, m.ROUNDS), (older.SEED, older.ROUNDS), "the rounds are bram_a's")
        self.assertEqual(DESIGN["ram"]["arithmetic"]["seed"], "0x9e3779b97")
        self.assertEqual([(r["turn"], r["down"], int(r["add"], 16)) for r in DESIGN["ram"]["arithmetic"]["rounds"]], list(m.ROUNDS))
        for text in ("36'h9_E377_9B97", "round(s, 7, 11, 36'h7_F4A7_C159)", "round(s, 13, 17, 36'hB_F584_76D1)", "round(round(s, 19, 9, 36'h1_CE4E_5B94), 5, 15, 36'h9_4D04_9BB1)"):
            self.assertIn(text, REGS)
        # about as many ones as zeros at every bit, and in every word content
        sample = [(h, i) for h in range(0, 120, 7) for i in range(0, 1024, 9)]
        for mm in range(20):
            ones = [sum(again(mm, h, i) >> b & 1 for h, i in sample) for b in range(18)]
            self.assertTrue(all(0.44 < o / len(sample) < 0.56 for o in ones), (mm, min(ones), max(ones), len(sample)))
        # no content is the sum of others: over the cells of 6 words the 20 word contents and the constant are 21 vectors of 108 places, and none follows from the rest
        cells = [(h, i, b) for h, i in ((0, 0), (17, 300), (119, 1023), (64, 1), (5, 512), (90, 77)) for b in range(18)]
        rows = [sum((again(mm, h, i) >> b & 1) << x for x, (h, i, b) in enumerate(cells)) for mm in range(20)] + [(1 << len(cells)) - 1]
        basis: dict[int, int] = {}
        for v in rows:
            while v and v.bit_length() - 1 in basis:
                v ^= basis[v.bit_length() - 1]
            self.assertTrue(v, "a word content is the sum of others at these cells")
            basis[v.bit_length() - 1] = v
        # and no two halves are loaded alike
        self.assertEqual(len({tuple(m.word(24, h, i) for i in range(8)) for h in range(120)}), 120)

    def test_the_signature_is_what_the_description_says(self) -> None:
        m = self.m
        self.assertEqual(m.signature([]), 0)
        self.assertEqual(m.signature([0x2_5678]), 0x5678 + 2)
        self.assertEqual(m.signature([0x3_FFFF, 0]), (0xFFFF + 3) << 5)
        self.assertEqual((m.signature([1, 2]), m.signature([2, 1])), (34, 65), "the order of the words counts")
        self.assertEqual(m.differing(24, 24, 4), 0)
        self.assertEqual(m.differing(0, 1, 4), 4096)
        self.assertEqual(m.differing(17, 0, 4), 2048, "digit 15 is the lowest digit of the half: every other memory is all ones")
        self.assertEqual((m.signature_b([]), m.signature_b([0x1A5]), m.signature_b([1, 2])), (0, 0x1A5, 34))

    def test_port_b_holds_the_bits_of_port_a_as_the_rule_for_widths_says(self) -> None:
        m = self.m
        w = 0b10_1100_1010_0101_0011                                   # parity bits 1, 0; data 0xCA53
        self.assertEqual([m.word_b(w, t, 1) for t in range(16)], [w >> t & 1 for t in range(16)])
        self.assertEqual([m.word_b(w, t, 2) for t in range(16)], [w >> (t & ~1) & 3 for t in range(16)])
        self.assertEqual([m.word_b(w, t, 4) for t in range(16)], [w >> (t & ~3) & 15 for t in range(16)])
        self.assertEqual([m.word_b(w, t, 9) for t in range(16)], [0x053] * 8 + [0x1CA] * 8, "the low byte with parity bit 0, the high byte with parity bit 1")
        for width, bit in ((3, 0), (18, 0), (1, 16), (9, -1)):
            with self.assertRaises(ValueError):
                m.word_b(w, bit, width)
        self.assertEqual([m.width_b(h) for h in (0, 1, 2, 3, 4, 117, 118, 119)], [1, 2, 4, 9, 1, 2, 4, 9])
        self.assertEqual(sorted(s["width_b"] for s in DESIGN["ram"]["halves"]), [1] * 30 + [2] * 30 + [4] * 30 + [9] * 30)
        self.assertEqual((m.words_b(4), m.words_b(120), m.words_b(1), m.words_b(4, 32)), (30720, 921600, 16384, 960))
        self.assertEqual(list(m.every_word_b(24, 4, 1)), [m.word_b(m.word(24, h, 0), t, m.width_b(h)) for h in range(4) for t in range(0, 16, (1, 2, 4, 8)[h])])
        self.assertEqual((m.differing_b(0, 1, 4), m.differing_b(24, 24, 4, 8)), (30720, 0))
        self.assertEqual(DESIGN["ram"]["width_b"]["widths"], [1, 2, 4, 9])
        for text in ("localparam integer WB = (g % 4 == 0) ? 1 : (g % 4 == 1) ? 2 : (g % 4 == 2) ? 4 : 9;", "localparam [3:0] LOW = (WB == 1) ? 4'b0000 : (WB == 2) ? 4'b0001 : (WB == 4) ? 4'b0011 : 4'b0111;",
                     "assign dout_b[g] = (WB == 1) ? {8'd0, db[0]} : (WB == 2) ? {7'd0, db[1:0]} : (WB == 4) ? {5'd0, db[3:0]} : {qb[0], db[7:0]};"):
            self.assertIn(text, REGS)

    def test_the_source_has_one_memory_a_site_loaded_with_the_first_word_content(self) -> None:
        self.assertEqual(len(re.findall(r"\bRAMB18E1\b", CODE)), 1, "one instance, in a loop over the halves")
        self.assertIn("for (g = 0; g < 128; g = g + 1) begin : at\n            if (g < N_HALVES) begin : there", REGS)
        self.assertRegex(REGS, r"parameter integer N_HALVES = 120\b")
        self.assertRegex(REGS, r"parameter \[9:0\] LAST_ADDRESS = 10'd1023\b", "a pass ends at an earlier address in the bench alone")
        self.assertNotIn("LAST_ADDRESS", (PLD / "bram_b_top.v").read_text())
        inits = re.findall(r"\.INIT_([0-9A-F]{2})\(init_data\(g, (\d+)\)\)", REGS)
        pars = re.findall(r"\.INITP_([0-9A-F]{2})\(init_par\(g, (\d+)\)\)", REGS)
        self.assertEqual(inits, [(f"{y:02X}", str(y)) for y in range(64)])
        self.assertEqual(pars, [(f"{y:02X}", str(y)) for y in range(8)])
        self.assertEqual(len(re.findall(r"\.INITP?_[0-9A-F]{2}\(", REGS)), 72, "no value of a memory is given any other way")
        self.assertIn("p = word_of(6'd0, half, 16 * yy + j);\n                init_data[16 * j +: 16] = p[15:0];", REGS)
        self.assertIn("p = word_of(6'd0, half, 128 * yy + j);\n                init_par[2 * j +: 2] = p[17:16];", REGS)
        self.assertEqual(DESIGN["ram"]["loaded_with"], "w0, content 24, through the primitive's INIT and INITP values")
        for text in ('.RAM_MODE("TDP"), .READ_WIDTH_A(18), .WRITE_WIDTH_A(18), .READ_WIDTH_B(WB), .WRITE_WIDTH_B(WB)', '.DOA_REG(0), .DOB_REG(0), .WRITE_MODE_A("NO_CHANGE"), .WRITE_MODE_B("NO_CHANGE")',
                     ".WEBWE(4'h0), .DIBDI(16'h0), .DIPBDIP(2'h0)", ".RSTRAMARSTRAM(1'b0)", ".RSTRAMB(1'b0)", ".ADDRARDADDR({e_index, 4'b1111}), .WEA({2{writes_now}})",
                     ".ADDRBWRADDR({e_index, e_sub | LOW})", ".ENARDEN(en_a[g])", ".ENBWREN(en_b[g])"):
            self.assertIn(text, REGS)
        self.assertFalse(re.findall(r"\b(RAM\d+\w*|SRL\w+|FIFO\w+|RAMB36\w*)\b", CODE), "no other memory")
        arrays = re.findall(r"^\s*(\(\* [^)]*\*\) )?reg\s+\[[^\]]+\]\s+\w+\s+\[", CODE, re.M)
        self.assertEqual(arrays, ['(* shreg_extract = "no" *) '] * 2 + ['(* ram_style = "registers" *) '] * 4,
                         "the arrays: two of eight registers each that every edge writes whole; what is held of the outputs, and the three of the log, kept registers")
        top = (PLD / "bram_b_top.v").read_text()
        self.assertIn("BUFGCE mem_buf (.I(fclkclk[0]), .CE(!mem_stop), .O(clk_mem));", top)

    def test_the_registers_and_what_the_image_may_write(self) -> None:
        header = (ROOT / "prober" / "sm.h").read_text()
        for k, name in enumerate(["ID", "COMMAND", "COUNT", "WORD", "DATA", "PARITY", "SIGNATURE", "OTHER"]):
            self.assertEqual(list(DESIGN["registers"])[k], name)
            self.assertEqual(int(DESIGN["registers"][name]["offset"], 16), 4 * k)
            self.assertRegex(REGS, rf"R_{name} = 3'd{k}\b", name)
        self.assertEqual(int(re.search(r"#define PL_BASE\s+0x([0-9A-Fa-f]+)u", header).group(1), 16), int(DESIGN["base"], 16))
        writable = int(re.search(r"#define PL_WRITABLE9\s+\(PL_WRITABLE \| \(1u << PL_SRL_DATA\)\)\s+/\* (0x[0-9A-Fa-f]+) \*/", header).group(1), 16)
        taken = re.findall(r"^\s+R_(\w+):", REGS.split("case (wr_sel)")[1].split("default: ;")[0], re.M)
        self.assertEqual(taken, ["COMMAND", "WORD", "DATA", "PARITY"], "the registers a write changes")
        for name in taken:
            self.assertTrue(writable >> int(DESIGN["registers"][name]["offset"], 16) & 1, f"{name}: the image lets a run of stage 9 or 10 write it")
        self.assertIn("parameter [31:0] ID_WORD = 32'h4252_4231", REGS)
        self.assertEqual(DESIGN["id"], "0x42524231")
        self.assertNotIn(DESIGN["id"], [json.loads((ROOT / "pl" / d / "design.json").read_text())["id"] for d in ("s2a", "s2b", "s3a", "s3b", "s5a", "s5b", "bram_a")])
        self.assertEqual((DESIGN["do"], DESIGN["show"]), ({"fill": 1, "check": 2, "sweep": 3, "end": 4, "forget": 5, "check_b": 6, "put": 7},
                                                          {"differed": 0, "passes": 1, "state": 2, "dna_low": 3, "dna_high": 4, "record": 5, "log": 6}))
        older = json.loads((ROOT / "pl" / "bram_a" / "design.json").read_text())
        self.assertTrue(older["do"].items() <= DESIGN["do"].items() and older["show"].items() <= DESIGN["show"].items(), "what bram_a's commands are, these are")
        self.assertRegex(REGS, r"DO_FILL = 4'd1, DO_CHECK = 4'd2, DO_SWEEP = 4'd3, DO_END = 4'd4, DO_FORGET = 4'd5, DO_CHECK_B = 4'd6, DO_PUT = 4'd7;")
        self.assertEqual(DESIGN["record"], {"events": 0, "moved_a": [1, 2, 3, 4], "moved_b": [5, 6, 7, 8], "logged": 9, "log_entries": 64, "log_words": {"count": 0, "what": 1, "value": 2}})
        self.assertIn("localparam integer LOG = 64;", REGS)

    def test_the_description_says_nothing_of_where_a_memory_lies(self) -> None:
        self.assertEqual(sorted(DESIGN), ["base", "clock", "do", "id", "name", "ram", "record", "registers", "schema", "schema_version", "show", "sites_chosen", "what"])
        self.assertEqual({tuple(sorted(s)) for s in DESIGN["ram"]["halves"]}, {("cell", "half", "name", "width_b")})
        text = json.dumps(DESIGN).lower()
        for w in ("frame", "column", "block type", "minor", "ramb36", "upper", "lower", " pair"):
            self.assertNotIn(w, text, w)


class TheRecordOfTheBuild(unittest.TestCase):
    def test_it_is_the_record_of_these_sources(self) -> None:
        self.assertEqual(sorted(BUILT["sources"]), sorted(["pl/bram_b/bram_b_top.v", "pl/bram_b/bram_b_regs.v", "imported/fabricmap/carrier_axi3_lite.v", "pl/bram_b/bram_b.xdc",
                                                           "pl/bram_b/placed.tcl", "pl/bram_b/ramb18_sites.txt", "pl/bram_b/build_bram_b.tcl"]))
        for rel, digest in BUILT["sources"].items():
            self.assertEqual(sha(ROOT / rel), digest, f"{rel} has changed since the design was built: the record and the bitstream are of another source")
        self.assertEqual((BUILT["part"], BUILT["name"], BUILT["vivado"], BUILT["clock_period_ns"]), ("xc7z010clg400-1", "bram_b", "2025.2", 10.0))
        self.assertTrue(BUILT["setup_slack_ns"] >= 0 and BUILT["hold_slack_ns"] >= 0)

    def test_every_memory_is_on_its_site_at_its_width(self) -> None:
        self.assertEqual(BUILT["memory_primitives"], {s["cell"]: {"site": s["name"], "primitive": "RAMB18E1", "width_b": s["width_b"]} for s in DESIGN["ram"]["halves"]})

    def test_the_bitstream_is_the_one_the_record_names(self) -> None:
        (d,) = stage_designs.of_bram_b()
        self.assertEqual((d["name"], d["record"], d["sha256"], d["bytes"]), ("bram_b.bit", "pl/bram_b/build.json", BUILT["bitstream"]["sha256"], BUILT["bitstream"]["bytes"]))
        stage_designs.stage()
        self.assertEqual((sha(d["copy"]), d["copy"].stat().st_size), (d["sha256"], d["bytes"]), "the copy in git")
        self.assertEqual(sha(d["staged"]), d["sha256"], "what is staged")
        self.assertNotIn(d["sha256"], {x["sha256"] for x in stage_designs.designs() + stage_designs.family() + stage_designs.family_b() + stage_designs.of_bram()})


class ClosedBook(unittest.TestCase):
    def test_vivado_is_asked_for_nothing_the_rule_excludes(self) -> None:
        raw = (PLD / "build_bram_b.tcl").read_text()
        text = "\n".join(ln.split("#")[0] if not ln.lstrip().startswith("puts") else ln for ln in raw.splitlines())
        for forbidden in ("logic_location", "mask_file", "readback_file", "-bin_file", "essential", "report_", "write_checkpoint", "write_edif",
                          "write_verilog", "write_cfgmem", "get_tiles", "get_bels", "get_pips", "get_nodes", "get_wires", "get_site_pips", "get_sites", "RPM", "TILE"):
            self.assertNotIn(forbidden, text, forbidden)
        self.assertEqual(re.findall(r"\bwrite_\w+", text), ["write_bitstream"])
        self.assertEqual(re.findall(r"get_property (\S+)", text), ["REF_NAME", "NAME", "LOC", "$prop", "$prop", "REF_NAME", "READ_WIDTH_B", "SLACK", "SLACK", "PERIOD"],
                         "what is asked of a cell by name: what it is, what it is called, which site it is on, its settings — and of the clock")
        self.assertIn("foreach {prop value} [list RAM_MODE TDP READ_WIDTH_A 18 WRITE_WIDTH_A 18 READ_WIDTH_B $wb WRITE_WIDTH_B $wb DOA_REG 0 DOB_REG 0 WRITE_MODE_A NO_CHANGE WRITE_MODE_B NO_CHANGE] {", text)

    def test_placement_routing_and_timing_are_asked_as_in_s2b(self) -> None:
        a, b = (PLD / "build_bram_b.tcl").read_text(), (ROOT / "pl" / "s2b" / "build_s2b.tcl").read_text()
        part = lambda t: t.split("# ---- 3. routed, and in time\n")[1].split("timing is not met")[0]  # noqa: E731
        self.assertEqual(part(a), part(b))

    def test_nothing_in_the_design_names_the_database_or_a_frame_address(self) -> None:
        for path in PLD.iterdir():
            if path.name == "__pycache__":
                continue
            text = path.read_text()
            for w in ("prjxray", "segbits", "tilegrid", "baseaddr", "frame address"):
                self.assertNotIn(w, text.lower(), f"{path.name}: {w}")
            self.assertFalse(re.findall(r"\bFAR\b", text), f"{path.name}: the address register's name")
            self.assertFalse(re.findall(r"0x00[048c][0-9a-f]{5}\b", text, re.I), f"{path.name}: a number shaped like a frame address")


if __name__ == "__main__":
    unittest.main()
