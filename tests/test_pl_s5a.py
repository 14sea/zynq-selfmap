"""The probe design s5a (pl/s5a) and the members of its family — docs/s5_plan.md, sections 4 and 11.

What can be held on the host, as for s2b: that the design simulates as its description says, behind the AXI3 front
that was copied; that the files one program writes are what it writes, and are the rule section 4 fixed; that the
numbers of the cells and the words of the members are such that the method can work; that the prober's image may
write what this design needs written; that the record of the build is the record of these sources and of the staged
bitstreams; and that nothing in the design's directory asks Vivado for what the closed-book rule excludes."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "host"))
import scratch_dirs  # noqa: E402
import stage_designs  # noqa: E402
from test_pl_s2a import IMPORTED, UNISIMS, bench, sha  # noqa: E402

PLD = ROOT / "pl" / "s5a"
DESIGN = json.loads((PLD / "design.json").read_text())
BUILT = json.loads((PLD / "build.json").read_text())
MEMBERS = ["zero", "one", "d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "d8", "d9", "d10", "d11", "d12", "d13", "d14",
           "w1", "w2", "w3", "w4", "w5", "w6", "w7", "w8", "w9", "w10", "w11", "w12", "w13", "w14", "w15", "w16"]
POSITIONS = ["A6LUT", "B6LUT", "C6LUT", "D6LUT"]


def maker():
    spec = importlib.util.spec_from_file_location("make_s5a", PLD / "make_s5a.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def hashed(n: int) -> int:
    """The word of number n: written here again."""
    mask = (1 << 64) - 1
    x = (0x9E3779B97F4A7C15 * n) & mask
    x ^= x >> 29
    x = (x * 0xBF58476D1CE4E5B9) & mask
    return x ^ (x >> 32)


def stored_members() -> dict[str, list[int]]:
    """members.tcl read as Vivado reads it."""
    text = (PLD / "members.tcl").read_text()
    return {name: [int(w, 16) for w in words.split()] for name, words in re.findall(r"^    (\w+) \{\n([0-9A-F\s]+)\}", text, re.M)}


def rank(rows: list[int]) -> int:
    """Over the numbers 0 and 1 without carry: how many of the rows no sum of others gives."""
    basis: dict[int, int] = {}
    for r in rows:
        while r and r.bit_length() in basis:
            r ^= basis[r.bit_length()]
        if r:
            basis[r.bit_length()] = r
    return len(basis)


class TheBench(unittest.TestCase):
    SOURCES = (PLD / "tb_s5a.v", PLD / "s5a_regs.v", IMPORTED / "carrier_axi3_lite.v", UNISIMS / "LUT6.v")

    def test_the_design_behind_the_front_does_what_its_description_says(self) -> None:
        out = bench("tb_s5a", *self.SOURCES)
        self.assertRegex(out, r"S5A BENCH PASS: \d{4} checks", out[-600:])
        self.assertNotIn("FAIL", out)

    def test_a_register_file_that_is_not_the_design_fails_the_bench_and_does_not_stall_it(self) -> None:
        src = (PLD / "s5a_regs.v").read_text()
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbroken5_"))
        for name, old, new, says in (
                ("no write response", "                s_bvalid <= 1'b1;\n", "", "no write response"),
                ("no read data", "                s_rvalid <= 1'b1;\n", "", "no read data"),
                ("two inputs of a LUT exchanged", "lut2 (.O(o[4*s+2]),\n                .I0(lut_addr[0]), .I1(lut_addr[1])",
                 "lut2 (.O(o[4*s+2]),\n                .I0(lut_addr[1]), .I1(lut_addr[0])", "32 LUTs give what they hold"),
                ("two LUTs of a site exchanged", "INIT(init_of(FIRST + 4 * s + 1))", "INIT(init_of(FIRST + 4 * s + 2))", "32 LUTs give what they hold"),
                ("the words are those of another member", "FIRST = 8192", "FIRST = 7680", "32 LUTs give what they hold"),
                ("the word register does nothing", "data_r <= o[{word, 5'd0} +: 32];", "data_r <= o[31:0];", "32 LUTs give what they hold"),
                ("the parity leaves a word out", "check_r <= {^par_r, &all_r, |any_r};", "check_r <= {^par_r[14:0], &all_r, |any_r};", "CHECK"),
                ("all is said where one is wanting", "check_r <= {^par_r, &all_r, |any_r};", "check_r <= {^par_r, &all_r[14:0], |any_r};", "one LUT gives a zero, the last"),
                ("one is not seen", "check_r <= {^par_r, &all_r, |any_r};", "check_r <= {^par_r, &all_r, |any_r[15:1]};", "one LUT gives a one, the first")):
            with self.subTest(name):
                self.assertEqual(src.count(old), 1)
                (tmp / "regs.v").write_text(src.replace(old, new))
                out = bench("tb_s5a", PLD / "tb_s5a.v", tmp / "regs.v", *self.SOURCES[2:])
                self.assertIn("S5A BENCH FAIL", out)
                self.assertIn(says, out)
                self.assertNotIn("did not come to its end", out, "every wait is bounded: the bench ends by itself")


class OneRule(unittest.TestCase):
    def test_the_four_files_are_what_the_program_writes(self) -> None:
        m = maker()
        self.assertEqual((PLD / "s5a.xdc").read_text(), m.xdc())
        self.assertEqual((PLD / "placed.tcl").read_text(), m.placed())
        self.assertTrue((PLD / "members.tcl").read_text() == m.members_tcl(), "members.tcl")
        self.assertEqual(json.loads((PLD / "design.json").read_text()), json.loads(json.dumps(m.design())))
        self.assertEqual(DESIGN["members"]["words_sha256"], sha(PLD / "members.tcl"))

    def test_the_sites(self) -> None:
        """Section 4: the i-th site in the (i mod 23)-th of the SLICEL columns numbered 10 or above, at row (7 + 37 i)
        mod 100; and what the section says of them — every column in both halves, every row, the three situations."""
        slicem = {tuple(map(int, x)) for x in re.findall(r"^SLICE_X(\d+)Y(\d+)$", (ROOT / "pl" / "s2a" / "slicem_sites.txt").read_text(), re.M)}
        of_m = {x for x, _ in slicem}
        columns = [x for x in range(10, 44) if x not in of_m]
        self.assertEqual((len(columns), len(of_m)), (23, 15))
        names = [s["name"] for s in DESIGN["lut"]["sites"]]
        self.assertEqual(names, [f"SLICE_X{columns[i % 23]}Y{(7 + 37 * i) % 100}" for i in range(128)])
        self.assertEqual((len(set(names)), [s["site"] for s in DESIGN["lut"]["sites"]]), (128, list(range(128))))
        at = [tuple(map(int, re.match(r"SLICE_X(\d+)Y(\d+)$", n).groups())) for n in names]
        self.assertEqual({y for _, y in at}, set(range(100)), "every row")
        for x in columns:
            rows = [y for c, y in at if c == x]
            self.assertIn(len(rows), (5, 6))
            self.assertGreaterEqual(min(sum(y < 50 for y in rows), sum(y >= 50 for y in rows)), 2, f"column {x}: both halves")
        kinds = [("beside a SLICEM column" if x ^ 1 in of_m else "pair of SLICEL", x % 2) for x, _ in at]
        self.assertEqual({k: kinds.count(k) for k in set(kinds)}, {("beside a SLICEM column", 1): 60, ("pair of SLICEL", 0): 34, ("pair of SLICEL", 1): 34})

    def test_the_constraints_name_site_position_and_pins_of_every_lut(self) -> None:
        text = (PLD / "s5a.xdc").read_text()
        for s in DESIGN["lut"]["sites"]:
            self.assertEqual((s["cells"], s["positions"]), ([f"regs/at[{s['site']}].lut{k}" for k in range(4)], POSITIONS))
            for k, c in enumerate(s["cells"]):
                self.assertIn(f"set_property BEL {POSITIONS[k]} [get_cells {{{c}}}]\nset_property LOC {s['name']} [get_cells {{{c}}}]\n"
                              f"set_property LOCK_PINS {{I0:A1 I1:A2 I2:A3 I3:A4 I4:A5 I5:A6}} [get_cells {{{c}}}]\n", text)
        self.assertEqual((text.count("set_property LOC "), text.count("set_property BEL "), text.count("LOCK_PINS {")), (512, 512, 512))
        self.assertEqual(DESIGN["lut"]["pins"], {f"I{i}": f"A{i + 1}" for i in range(6)})

    def test_the_source_has_these_luts_and_no_memory(self) -> None:
        regs, top = (PLD / "s5a_regs.v").read_text(), (PLD / "s5a_top.v").read_text()
        code = lambda t: "\n".join(ln.split("//")[0] for ln in t.splitlines())  # noqa: E731
        self.assertEqual(re.findall(r'\(\* DONT_TOUCH = "yes" \*\) LUT6 #\(\.INIT\(init_of\(FIRST \+ 4 \* s \+ (\d)\)\)\) lut(\d) \(\.O\(o\[4\*s\+(\d)\]\)', regs),
                         [(str(k),) * 3 for k in range(4)])
        self.assertEqual(regs.count(".I0(lut_addr[0]), .I1(lut_addr[1]), .I2(lut_addr[2]), .I3(lut_addr[3]), .I4(lut_addr[4]), .I5(lut_addr[5])"), 4)
        self.assertIn("for (s = 0; s < N_SITES; s = s + 1) begin : at", regs)
        self.assertIn("parameter integer N_SITES = 128", regs)
        self.assertEqual(int(re.search(r"parameter integer FIRST = (\d+)", regs).group(1)), 512 * 16)
        for text in (code(regs), code(top)):
            self.assertEqual(re.findall(r"\b(?:RAM|SRL|FIFO)\w+\s+#?\(", text), [])
            self.assertFalse(re.findall(r"\b(?:reg|logic)\b[^;\n]*\]\s*\w+\s*\[", text), "an array of registers would be a memory nobody instantiated")
        self.assertEqual(top.replace("s5a", "s2a").split("module s2a_top")[1], (ROOT / "pl" / "s2a" / "s2a_top.v").read_text().split("module s2a_top")[1],
                         "the top level is s2a's, with this register file")

    def test_the_registers_and_what_the_image_may_write(self) -> None:
        header, regs = (ROOT / "prober" / "sm.h").read_text(), (PLD / "s5a_regs.v").read_text()
        for k, name in enumerate(["ID", "WORD", "COUNT", "LUT_ADDR", "LUT_DATA", "NONE", "CHECK", "NONE2"]):
            self.assertEqual(list(DESIGN["registers"])[k], name)
            self.assertEqual(int(DESIGN["registers"][name]["offset"], 16), 4 * k)
            self.assertRegex(regs, rf"R_{name} = 3'd{k}\b", name)
        self.assertEqual(int(re.search(r"#define PL_BASE\s+0x([0-9A-Fa-f]+)u", header).group(1), 16), int(DESIGN["base"], 16))
        self.assertIn("#define PL_WRITABLE        ((1u << PL_SCRATCH) | (1u << PL_RAM_ADDR) | (1u << PL_RAM_DATA) | (1u << PL_SRL_ADDR))", header)
        taken = re.findall(r"^\s+R_(\w+):\s+\w+\s+<=", regs.split("case (wr_sel)")[1].split("endcase")[0], re.M)
        self.assertEqual(taken, ["WORD", "LUT_ADDR"], "the registers a write changes: at 0x04 and 0x0c, as the image allows")
        self.assertIn("parameter [31:0] ID_WORD = 32'h5335_4131", regs)
        self.assertEqual(DESIGN["id"], "0x53354131")
        self.assertNotIn(DESIGN["id"], [json.loads((ROOT / "pl" / d / "design.json").read_text())["id"] for d in ("s2a", "s2b", "s3a", "s3b")])


class TheMembers(unittest.TestCase):
    """Section 4: the numbers of the cells, and why the words are there."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.m = maker()
        cls.held = stored_members()

    def test_the_words_of_every_member(self) -> None:
        self.assertEqual((list(self.held), DESIGN["members"]["names"]), (MEMBERS, MEMBERS))
        self.assertEqual({len(w) for w in self.held.values()}, {512})
        self.assertEqual((set(self.held["zero"]), set(self.held["one"])), ({0}, {(1 << 64) - 1}))
        for j in range(15):
            for lut in (0, 1, 2, 5, 64, 255, 256, 511):
                self.assertEqual(self.held[f"d{j}"][lut], sum(1 << a for a in range(64) if (64 * lut + a) >> j & 1), (j, lut))
        for n in range(1, 17):
            self.assertTrue(self.held[f"w{n}"] == [hashed(512 * n + lut) for lut in range(512)], n)

    def test_every_cell_spells_its_own_number_in_the_digits(self) -> None:
        for lut in range(512):
            for a in (0, 1, 31, 62, 63):
                self.assertEqual(sum((self.held[f"d{j}"][lut] >> a & 1) << j for j in range(15)), 64 * lut + a)

    def test_the_words_are_no_two_alike_and_none_near_all_zero_or_all_one(self) -> None:
        words = [w for n in range(1, 17) for w in self.held[f"w{n}"]]
        self.assertEqual(len(set(words)), 16 * 512)
        self.assertTrue(all(14 <= w.bit_count() <= 50 for w in words), sorted({w.bit_count() for w in words}))

    def test_no_member_is_a_sum_of_others(self) -> None:
        """A check bit is a sum, without carry, over cells. With the digits alone such a sum is again the number of
        a cell; a member of words that were itself a sum of the members before it would part nothing from anything."""
        whole = {name: sum(w << (64 * lut) for lut, w in enumerate(words)) for name, words in self.held.items()}
        self.assertEqual(rank([whole[n] for n in MEMBERS if n != "zero"]), 32)

    def test_a_sum_over_cells_spells_a_cell_in_the_digits_and_is_parted_from_it_by_the_words(self) -> None:
        """The argument of section 4, on sets of cells made by a fixed arithmetic: an odd number of cells, summed, reads
        in zero, one and d0 to d14 exactly as one cell does; under w1 to w15 none of 400 reads as that cell does."""
        bit = lambda name, n: self.held[name][n >> 6] >> (n & 63) & 1  # noqa: E731
        left, parted_by_the_first = 0, 0
        for t in range(400):
            cells = sorted({hashed(90000 + 1000 * t + i) % 32768 for i in range(101)})
            cells = cells if len(cells) % 2 else cells[:-1]
            like = 0
            for n in cells:
                like ^= n
            read = lambda name: sum(bit(name, n) for n in cells) & 1  # noqa: E731
            for name in MEMBERS[:17]:
                self.assertEqual(read(name), bit(name, like), name)
            parted_by_the_first += read("w1") != bit("w1", like)
            left += all(read(f"w{n}") == bit(f"w{n}", like) for n in range(1, 16))
        self.assertEqual(left, 0)
        self.assertTrue(150 <= parted_by_the_first <= 250, f"one member of words parts about half: {parted_by_the_first} of 400")

    def test_a_member_or_a_lut_there_is_not_is_refused(self) -> None:
        for name, lut in (("w0", 0), ("w17", 0), ("d15", 0), ("two", 0), ("one", 512), ("one", -1)):
            with self.subTest((name, lut)), self.assertRaises(ValueError):
                self.m.word(name, lut)


class TheRecordOfTheBuild(unittest.TestCase):
    def test_it_is_the_record_of_these_sources(self) -> None:
        self.assertEqual(sorted(BUILT["sources"]), sorted(["pl/s5a/s5a_top.v", "pl/s5a/s5a_regs.v", "imported/fabricmap/carrier_axi3_lite.v", "pl/s5a/s5a.xdc",
                                                           "pl/s5a/placed.tcl", "pl/s5a/members.tcl", "pl/s5a/build_s5a.tcl"]))
        for rel, digest in BUILT["sources"].items():
            self.assertEqual(sha(ROOT / rel), digest, f"{rel} has changed since the design was built: the record and the bitstreams are of another source")
        self.assertEqual((BUILT["part"], BUILT["name"], BUILT["vivado"], BUILT["clock_period_ns"]), ("xc7z010clg400-1", "s5a", "2025.2", 10.0))
        self.assertTrue(BUILT["setup_slack_ns"] >= 0 and BUILT["hold_slack_ns"] >= 0)

    def test_every_lut_is_on_its_site_and_position(self) -> None:
        self.assertEqual(BUILT["probe_luts"], {c: {"site": s["name"], "bel": p} for s in DESIGN["lut"]["sites"] for c, p in zip(s["cells"], s["positions"])})

    def test_the_thirty_three_bitstreams_are_the_ones_the_record_names(self) -> None:
        self.assertEqual(list(BUILT["members"]), MEMBERS)
        family = stage_designs.family()
        self.assertEqual([(d["name"], d["record"]) for d in family], [(f"s5a_{m}.bit", "pl/s5a/build.json") for m in MEMBERS])
        self.assertEqual((len({d["sha256"] for d in family}), {d["bytes"] for d in family}), (33, {2083859}), "thirty-three files, no two alike")
        stage_designs.stage()
        for d in family:
            self.assertEqual((sha(d["copy"]), d["copy"].stat().st_size), (d["sha256"], d["bytes"]), f"{d['name']}: the copy in git")
            self.assertEqual(sha(d["staged"]), d["sha256"], f"{d['name']}: what is staged")
        self.assertFalse({d["sha256"] for d in family} & {d["sha256"] for d in stage_designs.designs()})


class ClosedBook(unittest.TestCase):
    def test_vivado_is_asked_for_nothing_the_rule_excludes(self) -> None:
        raw = (PLD / "build_s5a.tcl").read_text()
        text = "\n".join(ln.split("#")[0] if not ln.lstrip().startswith("puts") else ln for ln in raw.splitlines())
        for forbidden in ("logic_location", "mask_file", "readback_file", "-bin_file", "essential", "report_", "write_checkpoint", "write_edif",
                          "write_verilog", "write_cfgmem", "get_tiles", "get_bels", "get_pips", "get_nodes", "get_wires", "get_site_pips", "get_sites", "RPM", "TILE"):
            self.assertNotIn(forbidden, text, forbidden)
        self.assertEqual(re.findall(r"\bwrite_\w+", text), ["write_bitstream"])
        self.assertNotIn("ROUTE", "\n".join(ln for ln in text.splitlines() if "puts" in ln), "the routes are compared in the script and written nowhere")
        self.assertNotRegex(text, r"\$(?:routed|out)\b[^\n]*\bputs\b|\bputs\b[^\n]*\$(?:routed|out)\b")

    def test_placement_routing_and_timing_are_asked_as_in_s2b(self) -> None:
        a, b = (PLD / "build_s5a.tcl").read_text(), (ROOT / "pl" / "s2b" / "build_s2b.tcl").read_text()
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
