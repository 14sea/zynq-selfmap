"""The probe design bram_a (pl/bram_a) — docs/bram_plan.md, sections 3 and 11.

What can be held on the host: that the design simulates as its description says, behind the AXI3 front that was
copied, with Vivado's own model of the block RAM — a fill, a check, the sweep, a word read alone, the clock of the
memories stopped, an output that moves; that a design that is not this one fails that bench; that the files one
program writes are what it writes; that the contents are what the plan says of them — every cell has one number, the
digits spell it, and the words follow from one another by no addition; that the source loads each memory through the
primitive's own values with the first of the words; that the prober's image may write what this design needs
written; that the record of the build is the record of these sources and of the staged bitstream; and that nothing
in the design's directory asks Vivado for what the closed-book rule excludes."""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "host"))
import scratch_dirs  # noqa: E402
import stage_designs  # noqa: E402
from test_pl_s2a import IMPORTED, UNISIMS, sha  # noqa: E402

PLD = ROOT / "pl" / "bram_a"
GLBL = UNISIMS.parent / "glbl.v"
DESIGN = json.loads((PLD / "design.json").read_text())
BUILT = json.loads((PLD / "build.json").read_text())
REGS = (PLD / "bram_a_regs.v").read_text()
NAMES = [f"RAMB36_X{x}Y{y}" for x in range(3) for y in range(20)]
M36 = (1 << 36) - 1


def maker():
    spec = importlib.util.spec_from_file_location("make_bram_a", PLD / "make_bram_a.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def bench(regs: Path, first: bool = False) -> str:
    """What the bench prints for this register file. With `first` it ends at its first failure."""
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbenchbram_"))
    c = subprocess.run(["iverilog", "-g2012", "-I", str(PLD), "-o", str(tmp / "b.vvp"), "-s", "tb_bram_a", "-s", "glbl", str(PLD / "tb_bram_a.v"), str(regs),
                        str(IMPORTED / "carrier_axi3_lite.v"), str(UNISIMS / "RAMB36E1.v"), str(UNISIMS / "DNA_PORT.v"), str(GLBL)], capture_output=True, text=True)
    errors = [ln for ln in (c.stdout + c.stderr).splitlines() if "Choosing typ expression" not in ln]
    if c.returncode or errors:
        return "DID NOT COMPILE: " + " | ".join(errors[:5])
    return subprocess.run(["vvp", "-n", str(tmp / "b.vvp")] + (["+first"] if first else []), capture_output=True, text=True, timeout=900).stdout


BROKEN = (
    # name, the text of the design, what it becomes, what the bench says first
    ("no write response", "                s_bvalid <= 1'b1;\n", "", "no write response"),
    ("no read data", "                s_rvalid <= 1'b1;\n", "", "no read data"),
    ("the die's number comes in the other way round", "dna   <= {dna[55:0], dna_out};", "dna   <= {dna_out, dna[56:1]};", "the low bits of DNA_PORT"),
    ("the die's number is one bit short", "if (dna_n == 6'd56) dna_at <= D_DONE;", "if (dna_n == 6'd55) dna_at <= D_DONE;", "the low bits of DNA_PORT"),
    ("a word read alone is the word before it", "                                e_index <= s_wdata[9:0];\n", "                                e_index <= s_wdata[9:0] - 10'd1;\n",
     "a word as loaded is not content 24"),
    ("the parity bits are not read", "R_PARITY:    s_rdata <= {28'd0, one_r[35:32]};", "R_PARITY:    s_rdata <= 32'd0;", "a word as loaded is not content 24"),
    ("a memory stays enabled through a word", "wire        reads_now  = (phase == 2'd0) &&", "wire        reads_now  = (phase != 2'd3) &&",
     "a word read through WORD enabled a memory more than once, or not at all"),
    ("a site that is none is read as site 0", "if (eng == E_IDLE && !command[15] && s_wdata[21:16] < N_SITES) begin", "if (eng == E_IDLE && !command[15]) begin",
     "a site that is none changed DATA"),
    ("the parity bits are left out of the signature", "                                    signature <= {sig[26:0], sig[31:27]} + got[31:0] + {28'd0, got[35:32]};",
     "                                    signature <= {sig[26:0], sig[31:27]} + got[31:0];", "the signature as loaded is not that of content 24"),
    ("the signature does not turn", "                                sig <= {sig[26:0], sig[31:27]} + got[31:0] + {28'd0, got[35:32]};",
     "                                sig <= sig + got[31:0] + {28'd0, got[35:32]};", "the signature as loaded is not that of content 24"),
    ("the memories are loaded with another content", "p = word_of(6'd0, site, 8 * yy + j);", "p = word_of(6'd1, site, 8 * yy + j);", "a word as loaded is not content 24"),
    ("the parity bits are loaded for the wrong words", "p = word_of(6'd0, site, 64 * yy + j);", "p = word_of(6'd0, site, 64 * yy + (j ^ 1));", "a word as loaded is not content 24"),
    ("a check compares the data bits alone", "if (got != want) differ <= differ + 32'd1;", "if (got[31:0] != want[31:0]) differ <= differ + 32'd1;",
     "the words that differ from another content"),
    ("a check compares the parity bits alone", "if (got != want) differ <= differ + 32'd1;", "if (got[35:32] != want[35:32]) differ <= differ + 32'd1;",
     "the words that differ from another content"),
    ("a fill writes the data bits alone", ".WEA({4{writes_now}}),", ".WEA({4{writes_now}}), .DIPADIP_X(1'b0),", "DID NOT COMPILE"),
    ("a fill does not write the parity bits", ".DIADI(want[31:0]), .DIPADIP(want[35:32]),", ".DIADI(want[31:0]), .DIPADIP(4'd0),", "the signature of a content that was filled"),
    ("a fill leaves the last word of a memory", "wire        writes_now = (phase == 2'd3) && (eng == E_FILL);", "wire        writes_now = (phase == 2'd3) && (eng == E_FILL) && (e_index != 10'd1023);",
     "the signature of a content that was filled"),
    ("a check writes what it wants", "wire        writes_now = (phase == 2'd3) && (eng == E_FILL);", "wire        writes_now = (phase == 2'd3) && (eng == E_FILL || eng == E_CHECK);",
     "a check enabled a memory more or less than once a word"),
    ("the digits of the address are those of the site", "else if (e_j < 6'd16)       content = {36{e_index[e_j - 6'd6]}};", "else if (e_j < 6'd16)       content = {36{e_site[0]}};",
     "the signature of a content that was filled"),
    ("the digits of the site are zero", "else                        content = {36{e_site[e_j - 6'd16]}};", "else                        content = 36'd0;",
     "the signature of a content that was filled"),
    ("a content there is none of is filled", "if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS", "if (eng == E_IDLE && !s_wdata[15] && !command[15]",
     "a content that is none was filled"),
    ("a transfer is answered while a fill goes on", "wire busy = (eng == E_FILL) || (eng == E_CHECK)", "wire busy = (eng == E_CHECK)",
     "the signature of a content that was filled"),
    ("a transfer behind a fill is answered some edges late", "wire busy = (eng == E_FILL) || (eng == E_CHECK) || (eng == E_ONE) || (sweeping && ending);",
     "wire busy = (eng == E_FILL) || (eng == E_CHECK) || (eng == E_ONE) || (sweeping && ending) || (count[6:0] != 7'd0);", "a read behind a fill was not answered just when the fill was done"),
    ("the sweep is not said to be going", "R_COMMAND:   s_rdata <= {15'd0, sweeping, command};", "R_COMMAND:   s_rdata <= {16'd0, command};", "the sweep is not said to be going"),
    ("the sweep ends where it is told to", "                                if (!sweeping || ending) begin\n", "                                if (1'b1) begin\n",
     "the sweep did not make three whole passes"),
    ("the passes are not counted", "if (sweeping) passes <= passes + 32'd1;", "", "the sweep did not make three whole passes"),
    ("a fill is begun with the clock of the memories stopped", "if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS", "if (eng == E_IDLE && s_wdata[5:0] < N_CONTENTS",
     "a memory was enabled while its clock was stopped"),
    ("the write that opens the clock begins a fill", "if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS", "if (eng == E_IDLE && !s_wdata[15] && s_wdata[5:0] < N_CONTENTS",
     "the write that opened the clock began a fill"),
    ("an output that moves is not said", "if (quiet == 3'd7 && |unlike) moved <= 1'b1;", "", "an output moved while nothing was enabled, and it is not said"),
    ("an output is said to move whenever a memory is read", "if (quiet == 3'd7 && |unlike) moved <= 1'b1;", "if (|unlike) moved <= 1'b1;", "the state does not say that the memories' clock is stopped"),
    ("what moved is never forgotten", "if (s_wdata[11:8] == DO_FORGET) moved <= 1'b0;", "", "what moved is not forgotten when told"),
)


class TheBench(unittest.TestCase):
    def test_the_models_of_the_primitives_are_where_vivado_ships_them(self) -> None:
        for path in (UNISIMS / "RAMB36E1.v", UNISIMS / "DNA_PORT.v", GLBL):
            self.assertTrue(path.is_file(), f"{path}: the bench needs Vivado's own model")

    def test_the_design_behind_the_front_does_what_its_description_says(self) -> None:
        out = bench(PLD / "bram_a_regs.v")
        self.assertRegex(out, r"BRAM_A BENCH PASS: \d{2,} checks", out[-600:])
        self.assertNotIn("FAIL", out)

    def test_a_design_that_is_not_this_one_fails_the_bench_and_does_not_stall_it(self) -> None:
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbrokenbram_"))
        for x, (name, old, new, _) in enumerate(BROKEN):
            self.assertEqual(REGS.count(old), 1, f"{name}: {old!r}")
            (tmp / f"changed{x}.v").write_text(REGS.replace(old, new))
        with ThreadPoolExecutor(max_workers=8) as pool:                 # each is a simulation of its own, and stops at its first failure
            outs = list(pool.map(lambda x: bench(tmp / f"changed{x}.v", first=True), range(len(BROKEN))))
        for (name, _, _, says), out in zip(BROKEN, outs):
            with self.subTest(name):
                if says == "DID NOT COMPILE":
                    self.assertTrue(out.startswith(says), out[:200])
                    continue
                self.assertIn("BRAM_A BENCH FAIL", out, out[-300:])
                self.assertEqual(re.findall(r"^FAIL at \d+: (.*)$", out, re.M)[:1], [says])
                self.assertNotIn("did not come to its end", out, "every wait is bounded: the bench ends by itself")

    def test_the_bench_has_two_memories_and_contents_of_every_kind(self) -> None:
        m = maker()
        self.assertEqual((m.BENCH_SITES, len(m.BENCH_CONTENTS)), (2, 8))
        kinds = {"zero" if k == 0 else "one" if k == 1 else "bit" if k < 8 else "address" if k < 18 else "site" if k < 24 else "word" for k in m.BENCH_CONTENTS}
        self.assertEqual(kinds, {"zero", "one", "bit", "address", "site", "word"})
        self.assertIn(m.FIRST_WORD, m.BENCH_CONTENTS, "the content the memories are loaded with")
        self.assertEqual([k for k in m.BENCH_CONTENTS if 18 <= k < 24], [18], "the digit of the site that two memories differ in")
        self.assertEqual(m.BENCH_CONTENTS[:2], (7, 0), "digit 5 against zero: the two differ in the parity bits alone")
        self.assertEqual({m.word(7, s, i) for s in (0, 1) for i in (0, 1023)}, {0xF_0000_0000})
        self.assertEqual({s for s, _ in m.BENCH_WORDS}, set(range(m.BENCH_SITES)))
        self.assertTrue({0, 1023} <= {i for _, i in m.BENCH_WORDS}, "the first and the last address")
        for x, k in enumerate(m.BENCH_CONTENTS):                       # no line of the header is of a content the next cannot be told from
            self.assertGreater(m.differing(k, m.BENCH_CONTENTS[(x + 1) % len(m.BENCH_CONTENTS)], m.BENCH_SITES), 0, k)


class OneRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.m = maker()

    def test_the_four_files_are_what_the_program_writes(self) -> None:
        m = self.m
        for name, text in (("bram_a.xdc", m.xdc()), ("placed.tcl", m.placed()), ("design.json", json.dumps(m.design(), indent=1) + "\n"), ("bram_a_bench.vh", m.bench())):
            self.assertTrue((PLD / name).read_text() == text, name)

    def test_the_sites_are_every_site_vivado_listed_three_columns_of_twenty(self) -> None:
        listed = [ln for ln in (PLD / "ramb36_sites.txt").read_text().splitlines() if ln and not ln.startswith("#")]
        self.assertEqual(sorted(listed, key=lambda n: tuple(map(int, re.fullmatch(r"RAMB36_X(\d+)Y(\d+)", n).groups()))), NAMES)
        self.assertEqual(self.m.sites(), listed)
        self.assertEqual([(s["site"], s["name"], s["cell"]) for s in DESIGN["ram"]["sites"]], [(k, n, f"regs/at[{k}].there.ram") for k, n in enumerate(listed)])
        self.assertEqual(len(listed), 60)
        script = (PLD / "list_sites.tcl").read_text()
        self.assertIn("RAMB36_X*Y*", script)
        self.assertNotRegex("\n".join(ln.split("#")[0] for ln in script.splitlines()), r"get_tiles|get_bels|get_pips|get_nodes|get_wires|TILE|GRID|RPM|write_bitstream|report_")

    def test_the_constraints_put_each_memory_on_its_site_and_nothing_else(self) -> None:
        xdc = [ln for ln in (PLD / "bram_a.xdc").read_text().splitlines() if ln and not ln.startswith("#")]
        self.assertEqual(xdc[0], "create_clock -period 10.000 -name fclk0 [get_pins ps7/FCLKCLK[0]]")
        self.assertEqual(xdc[1:], [f"set_property LOC {s['name']} [get_cells {{{s['cell']}}}]" for s in DESIGN["ram"]["sites"]])
        placed = re.findall(r"^    \{(\S+)\} (\S+)$", (PLD / "placed.tcl").read_text(), re.M)
        self.assertEqual(placed, [(s["cell"], s["name"]) for s in DESIGN["ram"]["sites"]])

    def test_every_cell_has_one_number_of_22_digits(self) -> None:
        m, ram = self.m, DESIGN["ram"]
        self.assertEqual((ram["words"], ram["width"], ram["data_bits"], m.DIGITS), (1024, 36, 32, 22))
        n_sites = len(ram["sites"])
        self.assertEqual(n_sites * ram["words"] * ram["width"], 2_211_840)
        numbers = {s << 16 | i << 6 | b for s in (0, 1, 31, n_sites - 1) for i in (0, 1, 511, 1023) for b in range(36)}
        self.assertEqual(len(numbers), 4 * 4 * 36)
        self.assertLess(max(numbers), 1 << m.DIGITS)
        self.assertEqual((n_sites - 1) << 16 | 1023 << 6 | 35, max(numbers))
        for bit in (36, 63):
            with self.assertRaisesRegex(ValueError, "no cell's number"):
                m.cell(0, 5 << 16 | 7 << 6 | bit)
        for k, site, index in ((0, 64, 0), (0, 0, 1024), (44, 0, 0), (-1, 0, 0)):
            with self.assertRaises(ValueError):
                m.word(k, site, index)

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
        for n in [s << 16 | i << 6 | b for s in (0, 1, 2, 21, 42, 59) for i in (0, 1, 2, 340, 681, 1023) for b in (0, 1, 2, 21, 31, 32, 35)]:
            self.assertEqual(sum(m.cell(m.FIRST_DIGIT + j, n) << j for j in range(m.DIGITS)), n, n)
            self.assertEqual((m.cell(0, n), m.cell(1, n)), (0, 1))

    def test_the_words_are_the_arithmetic_the_plan_fixed_and_no_sum_of_others(self) -> None:
        m = self.m
        # the arithmetic, written here again
        def again(mm: int, site: int, index: int) -> int:
            s = (mm << 16 | site << 10 | index) ^ 0x9E3779B97
            for turn, down, k in ((7, 11, 0x7F4A7C159), (13, 17, 0xBF58476D1), (19, 9, 0x1CE4E5B94), (5, 15, 0x94D049BB1)):
                s = (s + ((s << turn | s >> 36 - turn) & M36) + k) & M36
                s ^= s >> down
            return s
        for mm, site, index in ((0, 0, 0), (0, 59, 1023), (1, 0, 0), (7, 13, 500), (19, 59, 1023), (19, 0, 1)):
            self.assertEqual(m.word(24 + mm, site, index), again(mm, site, index))
        self.assertEqual(DESIGN["ram"]["arithmetic"]["seed"], "0x9e3779b97")
        self.assertEqual([(r["turn"], r["down"], int(r["add"], 16)) for r in DESIGN["ram"]["arithmetic"]["rounds"]], list(m.ROUNDS))
        for text in ("36'h9_E377_9B97", "round(s, 7, 11, 36'h7_F4A7_C159)", "round(s, 13, 17, 36'hB_F584_76D1)", "round(round(s, 19, 9, 36'h1_CE4E_5B94), 5, 15, 36'h9_4D04_9BB1)"):
            self.assertIn(text, REGS)
        # about as many ones as zeros at every bit, and in every word content
        sample = [(s, i) for s in range(0, 60, 7) for i in range(0, 1024, 5)]
        for mm in range(20):
            ones = [sum(again(mm, s, i) >> b & 1 for s, i in sample) for b in range(36)]
            self.assertTrue(all(0.44 < o / len(sample) < 0.56 for o in ones), (mm, min(ones), max(ones), len(sample)))
        # no content is the sum of others: over the cells of 3 words the 20 word contents and the constant are 21 vectors of 108 places, and none follows from the rest
        cells = [(s, i, b) for s, i in ((0, 0), (17, 300), (59, 1023)) for b in range(36)]
        rows = [sum((again(mm, s, i) >> b & 1) << x for x, (s, i, b) in enumerate(cells)) for mm in range(20)] + [(1 << len(cells)) - 1]
        basis: dict[int, int] = {}
        for v in rows:
            while v and v.bit_length() - 1 in basis:
                v ^= basis[v.bit_length() - 1]
            self.assertTrue(v, "a word content is the sum of others at these cells")
            basis[v.bit_length() - 1] = v

    def test_the_signature_is_what_the_description_says(self) -> None:
        m = self.m
        self.assertEqual(m.signature([]), 0)
        self.assertEqual(m.signature([0x123456789]), 0x23456789 + 1)
        self.assertEqual(m.signature([0xF_FFFF_FFFF, 0]), ((0xFFFF_FFFF + 15 & 0xFFFF_FFFF) << 5 | (0xFFFF_FFFF + 15 & 0xFFFF_FFFF) >> 27) & 0xFFFF_FFFF)
        self.assertEqual((m.signature([1, 2]), m.signature([2, 1])), (34, 65), "the order of the words counts")
        self.assertEqual(m.differing(24, 24, 2), 0)
        self.assertEqual(m.differing(0, 1, 2), 2048)
        self.assertEqual(m.differing(18, 0, 2), 1024, "digit 16 is the lowest digit of the site: one memory of two is all ones")

    def test_the_source_has_one_memory_a_site_loaded_with_the_first_word_content(self) -> None:
        self.assertEqual(len(re.findall(r"\bRAMB36E1\b", "\n".join(ln.split("//")[0] for ln in REGS.splitlines()))), 1, "one instance, in a loop over the sites")
        self.assertIn("for (s = 0; s < 64; s = s + 1) begin : at\n            if (s < N_SITES) begin : there", REGS)
        self.assertRegex(REGS, r"parameter integer N_SITES = 60\b")
        inits = re.findall(r"\.INIT_([0-9A-F]{2})\(init_data\(s, (\d+)\)\)", REGS)
        pars = re.findall(r"\.INITP_([0-9A-F]{2})\(init_par\(s, (\d+)\)\)", REGS)
        self.assertEqual(inits, [(f"{y:02X}", str(y)) for y in range(128)])
        self.assertEqual(pars, [(f"{y:02X}", str(y)) for y in range(16)])
        self.assertEqual(len(re.findall(r"\.INITP?_[0-9A-F]{2}\(", REGS)), 144, "no value of a memory is given any other way")
        self.assertIn("p = word_of(6'd0, site, 8 * yy + j);\n                init_data[32 * j +: 32] = p[31:0];", REGS)
        self.assertIn("p = word_of(6'd0, site, 64 * yy + j);\n                init_par[4 * j +: 4] = p[35:32];", REGS)
        self.assertEqual(DESIGN["ram"]["loaded_with"], "w0, content 24, through the primitive's INIT and INITP values")
        for text in ('.RAM_MODE("TDP"), .READ_WIDTH_A(36), .WRITE_WIDTH_A(36), .READ_WIDTH_B(0), .WRITE_WIDTH_B(0)', ".DOA_REG(0), .DOB_REG(0)", '.WRITE_MODE_A("NO_CHANGE")',
                     ".ENBWREN(1'b0)", ".WEBWE(8'h00)", ".RSTRAMARSTRAM(1'b0)", ".ADDRARDADDR({1'b1, e_index, 5'b11111})"):
            self.assertIn(text, REGS)
        code = "\n".join(ln.split("//")[0] for ln in REGS.splitlines())
        self.assertFalse(re.findall(r"\b(RAM\d+\w*|SRL\w+|FIFO\w+|RAMB18\w*)\b", code), "no other memory")
        top = (PLD / "bram_a_top.v").read_text()
        self.assertIn("BUFGCE mem_buf (.I(fclkclk[0]), .CE(!mem_stop), .O(clk_mem));", top)

    def test_the_registers_and_what_the_image_may_write(self) -> None:
        header = (ROOT / "prober" / "sm.h").read_text()
        for k, name in enumerate(["ID", "COMMAND", "COUNT", "WORD", "DATA", "PARITY", "SIGNATURE", "OTHER"]):
            self.assertEqual(list(DESIGN["registers"])[k], name)
            self.assertEqual(int(DESIGN["registers"][name]["offset"], 16), 4 * k)
            self.assertRegex(REGS, rf"R_{name} = 3'd{k}\b", name)
        self.assertEqual(int(re.search(r"#define PL_BASE\s+0x([0-9A-Fa-f]+)u", header).group(1), 16), int(DESIGN["base"], 16))
        writable = int(re.search(r"#define PL_WRITABLE9\s+\(PL_WRITABLE \| \(1u << PL_SRL_DATA\)\)\s+/\* (0x[0-9A-Fa-f]+) \*/", header).group(1), 16)
        taken = re.findall(r"^\s+R_(\w+): begin$", REGS.split("case (wr_sel)")[1].split("default: ;")[0], re.M)
        self.assertEqual(taken, ["COMMAND", "WORD"], "the registers a write changes")
        for name in taken:
            self.assertTrue(writable >> int(DESIGN["registers"][name]["offset"], 16) & 1, f"{name}: the image lets a run of stage 9 or 10 write it")
        self.assertIn("parameter [31:0] ID_WORD = 32'h4252_4131", REGS)
        self.assertEqual(DESIGN["id"], "0x42524131")
        self.assertNotIn(DESIGN["id"], [json.loads((ROOT / "pl" / d / "design.json").read_text())["id"] for d in ("s2a", "s2b", "s3a", "s3b", "s5a", "s5b")])
        self.assertEqual((DESIGN["do"], DESIGN["show"]), ({"fill": 1, "check": 2, "sweep": 3, "end": 4, "forget": 5}, {"differed": 0, "passes": 1, "state": 2, "dna_low": 3, "dna_high": 4}))
        self.assertRegex(REGS, r"DO_FILL = 4'd1, DO_CHECK = 4'd2, DO_SWEEP = 4'd3, DO_END = 4'd4, DO_FORGET = 4'd5;")

    def test_the_description_says_nothing_of_where_a_memory_lies(self) -> None:
        self.assertEqual(sorted(DESIGN), ["base", "clock", "do", "id", "name", "ram", "registers", "schema", "schema_version", "show", "sites_chosen", "what"])
        self.assertEqual({tuple(sorted(s)) for s in DESIGN["ram"]["sites"]}, {("cell", "name", "site")})
        for w in ("frame", "column", "half", "block type", "minor"):
            self.assertNotIn(w, json.dumps(DESIGN).lower().replace("half of", ""), w)


class TheRecordOfTheBuild(unittest.TestCase):
    def test_it_is_the_record_of_these_sources(self) -> None:
        self.assertEqual(sorted(BUILT["sources"]), sorted(["pl/bram_a/bram_a_top.v", "pl/bram_a/bram_a_regs.v", "imported/fabricmap/carrier_axi3_lite.v", "pl/bram_a/bram_a.xdc",
                                                           "pl/bram_a/placed.tcl", "pl/bram_a/ramb36_sites.txt", "pl/bram_a/build_bram_a.tcl"]))
        for rel, digest in BUILT["sources"].items():
            self.assertEqual(sha(ROOT / rel), digest, f"{rel} has changed since the design was built: the record and the bitstream are of another source")
        self.assertEqual((BUILT["part"], BUILT["name"], BUILT["vivado"], BUILT["clock_period_ns"]), ("xc7z010clg400-1", "bram_a", "2025.2", 10.0))
        self.assertTrue(BUILT["setup_slack_ns"] >= 0 and BUILT["hold_slack_ns"] >= 0)

    def test_every_memory_is_on_its_site(self) -> None:
        self.assertEqual(BUILT["memory_primitives"], {s["cell"]: {"site": s["name"], "primitive": "RAMB36E1"} for s in DESIGN["ram"]["sites"]})

    def test_the_bitstream_is_the_one_the_record_names(self) -> None:
        (d,) = stage_designs.of_bram()
        self.assertEqual((d["name"], d["record"], d["sha256"], d["bytes"]), ("bram_a.bit", "pl/bram_a/build.json", BUILT["bitstream"]["sha256"], BUILT["bitstream"]["bytes"]))
        stage_designs.stage()
        self.assertEqual((sha(d["copy"]), d["copy"].stat().st_size), (d["sha256"], d["bytes"]), "the copy in git")
        self.assertEqual(sha(d["staged"]), d["sha256"], "what is staged")
        self.assertNotIn(d["sha256"], {x["sha256"] for x in stage_designs.designs() + stage_designs.family() + stage_designs.family_b()})


class ClosedBook(unittest.TestCase):
    def test_vivado_is_asked_for_nothing_the_rule_excludes(self) -> None:
        raw = (PLD / "build_bram_a.tcl").read_text()
        text = "\n".join(ln.split("#")[0] if not ln.lstrip().startswith("puts") else ln for ln in raw.splitlines())
        for forbidden in ("logic_location", "mask_file", "readback_file", "-bin_file", "essential", "report_", "write_checkpoint", "write_edif",
                          "write_verilog", "write_cfgmem", "get_tiles", "get_bels", "get_pips", "get_nodes", "get_wires", "get_site_pips", "get_sites", "RPM", "TILE"):
            self.assertNotIn(forbidden, text, forbidden)
        self.assertEqual(re.findall(r"\bwrite_\w+", text), ["write_bitstream"])
        self.assertEqual(re.findall(r"get_property (\w+)", text), ["REF_NAME", "NAME", "LOC", "REF_NAME", "SLACK", "SLACK", "PERIOD"],
                         "what is asked of a cell by name: what it is, what it is called, which site it is on — and what the loop over its settings asks")
        self.assertIn("foreach {prop value} {RAM_MODE TDP READ_WIDTH_A 36 WRITE_WIDTH_A 36 READ_WIDTH_B 0 WRITE_WIDTH_B 0 DOA_REG 0 DOB_REG 0 WRITE_MODE_A NO_CHANGE} {", text)

    def test_placement_routing_and_timing_are_asked_as_in_s2b(self) -> None:
        a, b = (PLD / "build_bram_a.tcl").read_text(), (ROOT / "pl" / "s2b" / "build_s2b.tcl").read_text()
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
