"""The probe design s5b (pl/s5b) and the members of its family — docs/s5_plan.md, section 21.

What can be held on the host, as for s5a: that the design simulates as its description and its nets say, behind the
AXI3 front that was copied; that the files one program writes are what it writes, and are the rule section 21 fixed;
that the nets have every kind the section asks for and do not go round; that in every member the address register at
zero leaves every LUT at zero, and at all ones at one, and that a LUT turned at address 0 turns just what hangs on it
at that member's input; that the prober's image may write what this design needs written; that the record of the
build is the record of these sources and of the staged bitstreams; and that nothing in the design's directory asks
Vivado for what the closed-book rule excludes."""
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

PLD = ROOT / "pl" / "s5b"
GLBL = UNISIMS.parent / "glbl.v"
DESIGN = json.loads((PLD / "design.json").read_text())
NETS = json.loads((PLD / "nets.json").read_text())
BUILT = json.loads((PLD / "build.json").read_text())
MEMBERS = ["p0", "p1", "p2", "p3", "p4", "p5"]
POSITIONS = ["A6LUT", "B6LUT", "C6LUT", "D6LUT"]
NAMES = ["SLICE_X11Y7", "SLICE_X11Y9", "SLICE_X18Y92", "SLICE_X18Y94", "SLICE_X25Y77", "SLICE_X25Y79", "SLICE_X33Y62", "SLICE_X33Y64",
         "SLICE_X40Y47", "SLICE_X40Y49", "SLICE_X14Y32", "SLICE_X14Y34", "SLICE_X21Y17", "SLICE_X21Y19", "SLICE_X27Y2", "SLICE_X27Y4"]   # section 21's table
DIGIT = [sum((a >> j & 1) << a for a in range(64)) for j in range(6)]


def maker():
    spec = importlib.util.spec_from_file_location("make_s5b", PLD / "make_s5b.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def bench(regs: Path, luts: Path = PLD / "s5b_luts.v") -> str:
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbench5b_"))
    c = subprocess.run(["iverilog", "-g2012", "-I", str(PLD), "-o", str(tmp / "b.vvp"), "-s", "tb_s5b", "-s", "glbl", str(PLD / "tb_s5b.v"), str(regs), str(luts),
                        str(IMPORTED / "carrier_axi3_lite.v"), str(UNISIMS / "LUT6.v"), str(UNISIMS / "DNA_PORT.v"), str(GLBL)], capture_output=True, text=True)
    errors = [ln for ln in (c.stdout + c.stderr).splitlines() if "Choosing typ expression" not in ln]
    if c.returncode or errors:
        return "DID NOT COMPILE: " + " | ".join(errors[:5])
    return subprocess.run(["vvp", "-n", str(tmp / "b.vvp")], capture_output=True, text=True, timeout=600).stdout


def gives(pins: list, words: list[int], address: int) -> list[int]:
    """What the 64 LUTs give: written here again — each LUT in the order of the nets, a LUT after all that feed it."""
    out = [0] * 64
    for y in NETS["order"]:
        out[y] = words[y] >> sum((out[p["lut"]] if "lut" in p else address >> p["register"] & 1) << j for j, p in enumerate(pins[y])) & 1
    return out


class TheBench(unittest.TestCase):
    def test_the_models_of_the_primitives_are_where_vivado_ships_them(self) -> None:
        for path in (UNISIMS / "LUT6.v", UNISIMS / "DNA_PORT.v", GLBL):
            self.assertTrue(path.is_file(), f"{path}: the bench needs Vivado's own model")

    def test_the_design_behind_the_front_does_what_its_description_and_its_nets_say(self) -> None:
        out = bench(PLD / "s5b_regs.v")
        self.assertRegex(out, r"S5B BENCH PASS: \d{4} checks", out[-600:])
        self.assertNotIn("FAIL", out)

    def test_a_design_that_is_not_this_one_fails_the_bench_and_does_not_stall_it(self) -> None:
        regs, luts = (PLD / "s5b_regs.v").read_text(), (PLD / "s5b_luts.v").read_text()
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbroken5b_"))
        edge = next((x, y, j) for y, pins in enumerate(NETS["pins"]) for j, p in enumerate(pins) for x in [p.get("lut")] if x is not None)
        on_register = next((y, j) for y, pins in enumerate(NETS["pins"]) for j, p in enumerate(pins) if p == {"register": j} and pins[(j + 1) % 6] == {"register": (j + 1) % 6})
        y, j = on_register
        for name, text, old, new, says in (
                ("no write response", regs, "                s_bvalid <= 1'b1;\n", "", "no write response"),
                ("no read data", regs, "                s_rvalid <= 1'b1;\n", "", "no read data"),
                ("the word register does nothing", regs, "data_r <= o[{word, 5'd0} +: 32];", "data_r <= o[31:0];", "32 LUTs give what the nets and the words make them give"),
                ("ONE reads the first LUT whatever its number", regs, "one_r  <= o[one];", "one_r  <= o[0];", "ONE reads the LUT of its number, alone"),
                ("a read is answered at once after a write", regs, " && (settle == 3'd0);", ";", "a read right behind a write waits until four edges have gone by"),
                ("the die's number is said to be in at once", regs, "R_DNA_HIGH: s_rdata <= {dna_at == D_DONE,", "R_DNA_HIGH: s_rdata <= {1'b1,", "DNA_HIGH says the number is in before it can be"),
                ("the die's number is one bit short", regs, "if (dna_n == 6'd56) dna_at <= D_DONE;", "if (dna_n == 6'd55) dna_at <= D_DONE;", "DNA_HIGH: the high 25 bits"),
                ("the die's number comes in the other way round", regs, "dna   <= {dna[55:0], dna_out};", "dna   <= {dna_out, dna[56:1]};", "DNA_LOW: the low 32 bits"),
                ("a net is left out: the input hangs on the register", luts, f".I{edge[2]}(o[{edge[0]}])", f".I{edge[2]}(a[{edge[2]}])", "32 LUTs give what the nets and the words make them give"),
                ("two inputs of a LUT exchanged", luts, f"lut{y} (.O(o[{y}]), " + ", ".join(f".I{i}({'o[%d]' % p['lut'] if 'lut' in p else 'a[%d]' % p['register']})" for i, p in enumerate(NETS["pins"][y])),
                 f"lut{y} (.O(o[{y}]), " + ", ".join(f".I{i}({'o[%d]' % p['lut'] if 'lut' in p else 'a[%d]' % ((j + 1) % 6 if i == j else j if i == (j + 1) % 6 else p['register'])})"
                                                      for i, p in enumerate(NETS["pins"][y])), "32 LUTs give what the nets and the words make them give")):
            with self.subTest(name):
                self.assertEqual(text.count(old), 1, old)
                (tmp / "changed.v").write_text(text.replace(old, new))
                out = bench(tmp / "changed.v", PLD / "s5b_luts.v") if text is regs else bench(PLD / "s5b_regs.v", tmp / "changed.v")
                self.assertIn("S5B BENCH FAIL", out)
                self.assertIn(says, out)
                self.assertNotIn("did not come to its end", out, "every wait is bounded: the bench ends by itself")


class OneRule(unittest.TestCase):
    def test_the_seven_files_are_what_the_program_writes(self) -> None:
        made = maker().files()
        self.assertEqual(sorted(made), ["design.json", "members.tcl", "nets.json", "placed.tcl", "s5b.xdc", "s5b_luts.v", "s5b_nets.vh"])
        for name, text in made.items():
            self.assertTrue((PLD / name).read_text() == text, name)
        self.assertEqual(DESIGN["members"]["words_sha256"], sha(PLD / "members.tcl"))

    def test_the_sites_are_sixteen_of_s5a_two_neighbours_in_each_of_eight_columns(self) -> None:
        """Section 21: the sites 5k and 5k + 46 of s5a's rule, k from 0 to 7 — and what the section says of them."""
        s5a = json.loads((ROOT / "pl" / "s5a" / "design.json").read_text())["lut"]["sites"]
        sites = DESIGN["lut"]["sites"]
        self.assertEqual([s["name"] for s in sites], NAMES)
        self.assertEqual([s["s5a_site"] for s in sites], [5 * (i // 2) + 46 * (i % 2) for i in range(16)])
        self.assertEqual([s["name"] for s in sites], [s5a[s["s5a_site"]]["name"] for s in sites], "the names are s5a's own for those sites")
        self.assertEqual([s["site"] for s in sites], list(range(16)))
        at = [tuple(map(int, re.match(r"SLICE_X(\d+)Y(\d+)$", n).groups())) for n in NAMES]
        for k in range(8):
            (x0, y0), (x1, y1) = at[2 * k], at[2 * k + 1]
            self.assertEqual((x1, y1, y0 >= 50), (x0, y0 + 2, y1 >= 50), "the neighbour: the same column and half, two rows on")
        self.assertEqual((len({x for x, _ in at}), sum(y >= 50 for _, y in at[::2]), sum(y < 50 for _, y in at[::2])), (8, 3, 5))
        of_m = {int(x) for x in re.findall(r"^SLICE_X(\d+)Y\d+$", (ROOT / "pl" / "s2a" / "slicem_sites.txt").read_text(), re.M)}
        kinds = [("beside a SLICEM column" if x ^ 1 in of_m else "pair of SLICEL", x % 2) for x, _ in at[::2]]
        self.assertEqual({k: kinds.count(k) for k in set(kinds)}, {("beside a SLICEM column", 1): 4, ("pair of SLICEL", 0): 3, ("pair of SLICEL", 1): 1})

    def test_s5_2_has_the_cells_of_every_one_of_these_luts_and_address_0_of_a_pair_in_one_frame(self) -> None:
        """Why these sites (section 21): the table of S5.2 has them, the four LUTs of a site with address 0 in one frame and two
        words, and the two sites of a pair in the same frame."""
        table = {t["lut"]: t for t in json.loads((ROOT / "evidence" / "s5_2_17A6" / "table.json").read_text())["luts"]}
        frames = []
        for s in DESIGN["lut"]["sites"]:
            four = [table[4 * s["s5a_site"] + k] for k in range(4)]
            self.assertEqual(([t["site"] for t in four], [t["position"] for t in four]), ([s["name"]] * 4, POSITIONS))
            self.assertEqual((len({t["places"][0][0] for t in four}), len({t["places"][0][1] for t in four})), (1, 2))
            frames.append(four[0]["places"][0][0])
        self.assertEqual(frames[::2], frames[1::2])
        self.assertEqual(len(set(frames)), 8)

    def test_the_constraints_name_site_position_and_pins_of_every_lut(self) -> None:
        text = (PLD / "s5b.xdc").read_text()
        for s in DESIGN["lut"]["sites"]:
            self.assertEqual((s["cells"], s["positions"]), ([f"regs/luts/lut{4 * s['site'] + k}" for k in range(4)], POSITIONS))
            for k, c in enumerate(s["cells"]):
                self.assertIn(f"set_property BEL {POSITIONS[k]} [get_cells {{{c}}}]\nset_property LOC {s['name']} [get_cells {{{c}}}]\n"
                              f"set_property LOCK_PINS {{I0:A1 I1:A2 I2:A3 I3:A4 I4:A5 I5:A6}} [get_cells {{{c}}}]\n", text)
        self.assertEqual((text.count("set_property LOC "), text.count("set_property BEL "), text.count("LOCK_PINS {")), (64, 64, 64))
        self.assertEqual(DESIGN["lut"]["pins"], {f"I{i}": f"A{i + 1}" for i in range(6)})
        self.assertEqual(re.findall(r"^set_multicycle_path (\d) -(\w+) -from \[get_cells \{regs/lut_addr_reg\[\*\]\}\] -to \[get_cells \{regs/data_r_reg\[\*\] regs/one_r_reg\}\]$", text, re.M),
                         [("2", "setup"), ("1", "hold")], "the one way that has two periods, and no other")
        self.assertEqual(text.count("multicycle"), 2)

    def test_the_source_has_these_luts_with_these_nets_and_no_memory(self) -> None:
        regs, top, luts = ((PLD / n).read_text() for n in ("s5b_regs.v", "s5b_top.v", "s5b_luts.v"))
        code = lambda t: "\n".join(ln.split("//")[0] for ln in t.splitlines())  # noqa: E731
        found = re.findall(r'^    \(\* DONT_TOUCH = "yes" \*\) LUT6 #\(\.INIT\(64\'h([0-9A-F]{16})\)\) lut(\d+) \(\.O\(o\[(\d+)\]\), (.*)\);$', luts, re.M)
        self.assertEqual([(int(a), int(b)) for _, a, b, _ in found], [(y, y) for y in range(64)])
        m = maker()
        for word, y, _, ins in found:
            self.assertEqual(int(word, 16), m.routed_word(int(y)))
            self.assertEqual(ins, ", ".join(f".I{j}({'o[%d]' % p['lut'] if 'lut' in p else 'a[%d]' % p['register']})" for j, p in enumerate(NETS["pins"][int(y)])))
        self.assertEqual(len({w for w, *_ in found}), 64, "a word of its own in every LUT: no two alike, and none a member's")
        self.assertFalse({int(w, 16) for w, *_ in found} & set(DIGIT))
        self.assertEqual(luts.count("LUT6"), 64)
        self.assertIn("s5b_luts luts (.a(lut_addr), .o(o));", regs)
        self.assertEqual(len(re.findall(r"\bDNA_PORT\b\s+#", code(regs))), 1)
        for text in (code(regs), code(top), code(luts)):
            self.assertEqual(re.findall(r"\b(?:RAM|SRL|FIFO)\w+\s+#?\(", text), [])
            self.assertFalse(re.findall(r"\b(?:reg|logic)\b[^;\n]*\]\s*\w+\s*\[", text), "an array of registers would be a memory nobody instantiated")
        self.assertEqual(top.replace("s5b", "s2a").split("module s2a_top")[1], (ROOT / "pl" / "s2a" / "s2a_top.v").read_text().split("module s2a_top")[1],
                         "the top level is s2a's, with this register file")

    def test_what_the_build_is_told_each_input_hangs_on_is_what_the_nets_say(self) -> None:
        text = (PLD / "placed.tcl").read_text()
        hangs = re.search(r"^set hangs \{\n(.*?)^\}", text, re.M | re.S).group(1).split()
        self.assertEqual(hangs, [f"l{p['lut']}" if "lut" in p else f"r{p['register']}" for pins in NETS["pins"] for p in pins])
        build = (PLD / "build_s5b.tcl").read_text()
        self.assertIn('if {$by ne $is} { lappend misplaced "$cell: $in is driven by $by, not by $is" }', build)
        self.assertIn('if {[llength $beside] != 64} { error', build)

    def test_the_registers_and_what_the_image_may_write(self) -> None:
        header, regs = (ROOT / "prober" / "sm.h").read_text(), (PLD / "s5b_regs.v").read_text()
        for k, name in enumerate(["ID", "WORD", "COUNT", "LUT_ADDR", "LUT_DATA", "ONE", "DNA_LOW", "DNA_HIGH"]):
            self.assertEqual(list(DESIGN["registers"])[k], name)
            self.assertEqual(int(DESIGN["registers"][name]["offset"], 16), 4 * k)
            self.assertRegex(regs, rf"R_{name} = 3'd{k}\b", name)
        self.assertEqual(int(re.search(r"#define PL_BASE\s+0x([0-9A-Fa-f]+)u", header).group(1), 16), int(DESIGN["base"], 16))
        writable = int(re.search(r"#define PL_WRITABLE9\s+\(PL_WRITABLE \| \(1u << PL_SRL_DATA\)\)\s+/\* (0x[0-9A-Fa-f]+) \*/", header).group(1), 16)
        taken = re.findall(r"^\s+R_(\w+):\s+\w+\s+<=", regs.split("case (wr_sel)")[1].split("endcase")[0], re.M)
        self.assertEqual(taken, ["WORD", "LUT_ADDR", "ONE"], "the registers a write changes")
        for name in taken:
            self.assertTrue(writable >> int(DESIGN["registers"][name]["offset"], 16) & 1, f"{name}: the image lets a run of stage 9 or 10 write it")
        self.assertIn("parameter [31:0] ID_WORD = 32'h5335_4231", regs)
        self.assertEqual(DESIGN["id"], "0x53354231")
        self.assertNotIn(DESIGN["id"], [json.loads((ROOT / "pl" / d / "design.json").read_text())["id"] for d in ("s2a", "s2b", "s3a", "s3b", "s5a")])

    def test_the_description_says_nothing_of_what_hangs_on_what(self) -> None:
        """Section 21: the programs that find the graph are given design.json. Nothing of the nets is in it."""
        text = json.dumps(DESIGN)
        self.assertNotIn("nets.json", text)
        self.assertEqual(sorted(DESIGN), ["base", "clock", "id", "lut", "members", "name", "registers", "schema", "schema_version", "sites_chosen", "what"])
        self.assertEqual(sorted(DESIGN["lut"]), ["cells", "lut_number", "luts_a_site", "pins", "primitive", "sites"])
        self.assertEqual({tuple(sorted(s)) for s in DESIGN["lut"]["sites"]}, {("cells", "name", "positions", "s5a_site", "site")})


class TheNets(unittest.TestCase):
    """Section 21: what the nets are to have, so that the sample can tell apart what it is asked about."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.m = maker()
        cls.pins = NETS["pins"]
        cls.edges = sorted((p["lut"], y, j) for y, pins in enumerate(cls.pins) for j, p in enumerate(pins) if "lut" in p)
        cls.loads = {x: sorted((y, j) for a, y, j in cls.edges if a == x) for x in {e[0] for e in cls.edges}}

    def test_every_input_hangs_on_one_thing_and_no_net_goes_round(self) -> None:
        self.assertEqual((len(self.pins), {len(p) for p in self.pins}), (64, {6}))
        for pins in self.pins:
            for p in pins:
                self.assertTrue(list(p) == ["lut"] and 0 <= p["lut"] < 64 or list(p) == ["register"] and 0 <= p["register"] < 6, p)
        rank = {y: i for i, y in enumerate(NETS["order"])}
        self.assertEqual(sorted(rank), list(range(64)))
        for x, y, _ in self.edges:
            self.assertLess(rank[x], rank[y], "a LUT is fed only by LUTs before it in the order")
        self.assertEqual((NETS["edges"], len(self.edges)), (92, 92), "about a quarter of the 384 inputs")

    def test_the_seed_is_the_first_from_which_the_rule_can_be_carried_out(self) -> None:
        self.assertEqual((NETS["seed"], self.m.SEED), (2, 2))
        with self.assertRaisesRegex(self.m.NoSuchNets, "^the 2 loads of LUT 33 lie in one column$"):
            self.m.nets(1)
        with self.assertRaisesRegex(self.m.NoSuchNets, "^a pair of sites has no LUT that feeds nothing$"):
            self.m.nets(22)
        self.assertNotEqual(self.m.nets(3)["pins"], self.pins, "another seed, other nets")

    def test_the_kinds_of_section_21_are_all_there_and_are_what_the_inputs_say(self) -> None:
        kinds = NETS["kinds"]
        self.assertEqual({k: len(v) for k, v in kinds.items()},
                         {"16 loads": 1, "8 loads": 2, "4 loads": 3, "2 loads": 3,
                          "three LUTs, the first feeding the second and the third, the second the third": 2,
                          "a row of three through the same input number": 3, "a row of three through different input numbers": 3,
                          "three inputs of one LUT on three LUTs": 2, "one net on two inputs of one LUT": 3,
                          "one load, within the site": 3, "one load, to the neighbour site": 3, "one load, to another column of the same half": 3,
                          "one load, to the other half": 3, "inputs on another bit of the register": 8, "feeds nothing": 18})
        said: list[tuple[int, int, int]] = []
        for n in (16, 8, 4, 2):
            for x, loads in kinds[f"{n} loads"]:
                self.assertEqual((len(loads), len({y for y, _ in loads})), (n, n))
                self.assertGreaterEqual(len({y // 8 for y, _ in loads}), 2, "loads in more than one column")
                self.assertEqual(self.loads[x], sorted(map(tuple, loads)), "these loads and no other")
                said += [(x, y, j) for y, j in loads]
        for (x, y, a), (x2, z, b), (y2, z2, c) in kinds["three LUTs, the first feeding the second and the third, the second the third"]:
            self.assertEqual((x2, y2, z2, len({x, y, z})), (x, y, z, 3))
            said += [(x, y, a), (x, z, b), (y, z, c)]
        for same in (True, False):
            for (x, y, a), (y2, z, b) in kinds["a row of three through the same input number" if same else "a row of three through different input numbers"]:
                self.assertEqual((y2, a == b, len({x, y, z})), (y, same, 3))
                said += [(x, y, a), (y, z, b)]
        for three in kinds["three inputs of one LUT on three LUTs"]:
            self.assertEqual((len({y for _, y, _ in three}), len({x for x, _, _ in three}), len({j for _, _, j in three})), (1, 3, 3))
            said += [tuple(e) for e in three]
        for x, y, two in kinds["one net on two inputs of one LUT"]:
            self.assertEqual((len(set(two)), self.loads[x]), (2, [(y, j) for j in two]))
            said += [(x, y, j) for j in two]
        rows = [int(n.split("Y")[1]) for n in NAMES]
        where = {"within the site": lambda x, y: x // 4 == y // 4,
                 "to the neighbour site": lambda x, y: x // 8 == y // 8 and x // 4 != y // 4,
                 "to another column of the same half": lambda x, y: x // 8 != y // 8 and (rows[x // 4] >= 50) == (rows[y // 4] >= 50),
                 "to the other half": lambda x, y: (rows[x // 4] >= 50) != (rows[y // 4] >= 50)}
        for kind, holds in where.items():
            for x, y, j in kinds[f"one load, {kind}"]:
                self.assertTrue(holds(x, y), (kind, x, y))
                self.assertEqual(self.loads[x], [(y, j)])
                said.append((x, y, j))
        self.assertEqual(sorted(said), self.edges, "every net is of one of the kinds, and is said once")
        self.assertEqual(kinds["feeds nothing"], [x for x in range(64) if x not in self.loads])
        self.assertEqual({x // 8 for x in kinds["feeds nothing"]}, set(range(8)), "at least one in each pair of sites")
        turned = dict(map(tuple, kinds["inputs on another bit of the register"]))
        for y, pins in enumerate(self.pins):
            for j, p in enumerate(pins):
                if "register" in p:
                    self.assertEqual(p["register"], (j + turned.get(y, 0)) % 6, (y, j))
        self.assertTrue(all(1 <= r <= 5 and sum("register" in p for p in self.pins[y]) >= 2 for y, r in turned.items()))

    def test_in_every_member_the_register_at_zero_leaves_every_lut_at_zero_and_at_all_ones_at_one(self) -> None:
        """The base of section 21. It does not need the nets to be these: with any nets that do not go round."""
        for j in range(6):
            self.assertEqual(self.m.word(f"p{j}", 17), DIGIT[j])
            for pins in (self.pins, self.m.nets(3)["pins"], self.m.nets(6)["pins"]):
                self.assertEqual(gives(pins, [DIGIT[j]] * 64, 0) if pins is self.pins else self.m.values(pins, [DIGIT[j]] * 64, 0), [0] * 64)
                self.assertEqual(self.m.values(pins, [DIGIT[j]] * 64, 63), [1] * 64)
        for address in (0, 1, 21, 42, 63):
            routed = [self.m.routed_word(y) for y in range(64)]
            self.assertEqual(self.m.values(self.pins, routed, address), gives(self.pins, routed, address), "the two ways of working it out agree")

    def test_a_lut_turned_at_address_0_turns_what_hangs_on_it_at_that_members_input_and_what_hangs_on_those(self) -> None:
        """The measurement of section 21, on the design's own nets: in p<j> a LUT turned over at address 0 turns the LUTs it
        reaches through inputs of number j, one after the other, and nothing else."""
        for j in range(6):
            words = [DIGIT[j]] * 64
            for x in range(64):
                over = list(words)
                over[x] ^= 1
                turned = {y for y, v in enumerate(gives(self.pins, over, 0)) if v}
                reach, grow = {x}, True
                while grow:
                    more = {y for a, y, i in self.edges if a in reach and i == j} - reach
                    reach, grow = reach | more, bool(more)
                self.assertEqual(turned, reach, (j, x))
        self.assertTrue(any(len({y for a, y, i in self.edges if a == x and i == j}) and any(b == y and i2 == j for y in {y for a, y, i in self.edges if a == x and i == j}
                                                                                            for b, _, i2 in self.edges) for x in range(64) for j in range(6)),
                        "somewhere a turn goes on through a second LUT: the reading has to part the two")

    def test_nets_that_go_round_are_refused(self) -> None:
        pins = json.loads(json.dumps(self.pins))
        x, y, j = self.edges[0]
        pins[x][0] = {"lut": y}
        with self.assertRaisesRegex(ValueError, "go round"):
            self.m.values(pins, [self.m.routed_word(i) for i in range(64)], 5)

    def test_a_member_or_a_lut_there_is_not_is_refused(self) -> None:
        for name, lut in (("p6", 0), ("d0", 0), ("zero", 0), ("p0", 64), ("p0", -1)):
            with self.subTest((name, lut)), self.assertRaises(ValueError):
                self.m.word(name, lut)

    def test_the_words_of_the_members_as_vivado_reads_them(self) -> None:
        text = (PLD / "members.tcl").read_text()
        held = {name: [int(w, 16) for w in words.split()] for name, words in re.findall(r"^    (\w+) \{\n([0-9A-F\s]+)\}", text, re.M)}
        self.assertEqual((list(held), DESIGN["members"]["names"]), (MEMBERS, MEMBERS))
        for j in range(6):
            self.assertEqual(held[f"p{j}"], [DIGIT[j]] * 64)
        self.assertEqual(DIGIT[0], 0xAAAAAAAAAAAAAAAA)
        self.assertEqual(DIGIT[5], 0xFFFFFFFF00000000)


class TheRecordOfTheBuild(unittest.TestCase):
    def test_it_is_the_record_of_these_sources(self) -> None:
        self.assertEqual(sorted(BUILT["sources"]), sorted(["pl/s5b/s5b_top.v", "pl/s5b/s5b_regs.v", "pl/s5b/s5b_luts.v", "imported/fabricmap/carrier_axi3_lite.v",
                                                           "pl/s5b/s5b.xdc", "pl/s5b/placed.tcl", "pl/s5b/members.tcl", "pl/s5b/build_s5b.tcl"]))
        for rel, digest in BUILT["sources"].items():
            self.assertEqual(sha(ROOT / rel), digest, f"{rel} has changed since the design was built: the record and the bitstreams are of another source")
        self.assertEqual((BUILT["part"], BUILT["name"], BUILT["vivado"], BUILT["clock_period_ns"]), ("xc7z010clg400-1", "s5b", "2025.2", 10.0))
        self.assertTrue(BUILT["setup_slack_ns"] >= 0 and BUILT["hold_slack_ns"] >= 0)

    def test_every_lut_is_on_its_site_and_position(self) -> None:
        self.assertEqual(BUILT["probe_luts"], {c: {"site": s["name"], "bel": p} for s in DESIGN["lut"]["sites"] for c, p in zip(s["cells"], s["positions"])})

    def test_the_six_bitstreams_are_the_ones_the_record_names(self) -> None:
        self.assertEqual(list(BUILT["members"]), MEMBERS)
        family = stage_designs.family_b()
        self.assertEqual([(d["name"], d["record"]) for d in family], [(f"s5b_{m}.bit", "pl/s5b/build.json") for m in MEMBERS])
        self.assertEqual((len({d["sha256"] for d in family}), {d["bytes"] for d in family}), (6, {2083859}), "six files, no two alike")
        stage_designs.stage()
        for d in family:
            self.assertEqual((sha(d["copy"]), d["copy"].stat().st_size), (d["sha256"], d["bytes"]), f"{d['name']}: the copy in git")
            self.assertEqual(sha(d["staged"]), d["sha256"], f"{d['name']}: what is staged")
        self.assertFalse({d["sha256"] for d in family} & {d["sha256"] for d in stage_designs.designs() + stage_designs.family()})


class ClosedBook(unittest.TestCase):
    def test_vivado_is_asked_for_nothing_the_rule_excludes(self) -> None:
        raw = (PLD / "build_s5b.tcl").read_text()
        text = "\n".join(ln.split("#")[0] if not ln.lstrip().startswith("puts") else ln for ln in raw.splitlines())
        for forbidden in ("logic_location", "mask_file", "readback_file", "-bin_file", "essential", "report_", "write_checkpoint", "write_edif",
                          "write_verilog", "write_cfgmem", "get_tiles", "get_bels", "get_pips", "get_nodes", "get_wires", "get_site_pips", "get_sites", "RPM", "TILE"):
            self.assertNotIn(forbidden, text, forbidden)
        self.assertEqual(re.findall(r"\bwrite_\w+", text), ["write_bitstream"])
        self.assertNotIn("ROUTE", "\n".join(ln for ln in text.splitlines() if "puts" in ln), "the routes are compared in the script and written nowhere")
        self.assertNotRegex(text, r"\$(?:routed|out)\b[^\n]*\bputs\b|\bputs\b[^\n]*\$(?:routed|out)\b")

    def test_placement_routing_and_timing_are_asked_as_in_s2b(self) -> None:
        a, b = (PLD / "build_s5b.tcl").read_text(), (ROOT / "pl" / "s2b" / "build_s2b.tcl").read_text()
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
