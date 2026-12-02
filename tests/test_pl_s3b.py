"""The probe design s3b (pl/s3b) — docs/s3_plan.md, sections 41 to 44.

What can be held on the host: that the design simulates as its description says, behind the AXI3 front that was
copied — eight flip-flops at each of 222 sites, of four kinds, the operations of one write, what PROBES reads, and
one pulse on CAP for one write of CAPTURE; that the script, the description, the source, the constraints, the build
script and the record of the build say the same thing; that what every site holds after every operation is what this
file reckons by itself; that the record of the build is the record of these sources and of the staged bitstream; and
that nothing in the design's directory asks Vivado for what the closed-book rule excludes — with what S3.4 added to
what is asked: the kind of each of the 222 sites, and the names of its positions."""
from __future__ import annotations

import concurrent.futures
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import scratch_dirs  # noqa: E402
import stage_designs  # noqa: E402

PLD = ROOT / "pl" / "s3b"
IMPORTED = ROOT / "imported" / "fabricmap"
# Vivado's simulation models of the primitives the design instantiates: behaviour, no position in configuration memory.
# The model of a flip-flop takes its start from Vivado's global module, which the bench has beside it.
UNISIMS = Path.home() / "Xilinx" / "2025.2" / "Vivado" / "data" / "verilog" / "src" / "unisims"
GLBL = UNISIMS.parent / "glbl.v"
KINDS = ["FDRE", "FDSE", "FDCE", "FDPE"]                # by a site's number, its remainder by four
MODELS = [UNISIMS / f"{k}.v" for k in KINDS] + [UNISIMS / "CAPTUREE2.v", GLBL]
DESIGN = json.loads((PLD / "design.json").read_text())
BUILT = json.loads((PLD / "build.json").read_text())
POSITIONS = ["AFF", "BFF", "CFF", "DFF", "A5FF", "B5FF", "C5FF", "D5FF"]   # position 0 to 7, as s3a's probes 0 to 7
# The sites, written here again (docs/s3_plan.md, section 42, point 2): s2b's 110, s3a's one, and the next X of each
SLICEM = [f"SLICE_X16Y{y}" for y in range(100)] + ["SLICE_X10Y7", "SLICE_X12Y44", "SLICE_X20Y81", "SLICE_X24Y18", "SLICE_X28Y55",
                                                   "SLICE_X30Y92", "SLICE_X32Y29", "SLICE_X34Y66", "SLICE_X38Y3", "SLICE_X42Y40", "SLICE_X10Y77"]
SLICEL = [re.sub(r"X(\d+)", lambda m: f"X{int(m.group(1)) + 1}", n) for n in SLICEM]
SITES = SLICEM + SLICEL
AS_S3A = 110


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def maker():
    spec = importlib.util.spec_from_file_location("make_s3b", PLD / "make_s3b.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def word(n: int) -> int:
    """The arithmetic of the initial values: written here again, from docs/s2_plan.md, section 46."""
    mask = (1 << 64) - 1
    x = (0x9E3779B97F4A7C15 * n) & mask
    x ^= x >> 29
    x = (x * 0xBF58476D1CE4E5B9) & mask
    return x ^ (x >> 32)


def kind(s: int) -> str:
    return "FDRE" if s == AS_S3A else KINDS[s % 4]


def init(s: int) -> int:
    return 0x69 if s == AS_S3A else word(s + 1) & 0xFF


def held(what: str, s: int) -> int:
    """What the eight of site s hold after an operation, bit k for position k: this file's own reckoning."""
    if what in ("loaded", "init"):
        return init(s)
    if what == "drive":
        return 0xFF if kind(s) in ("FDSE", "FDPE") else 0x00
    if what.startswith("byte "):
        return int(what[5:], 16)
    name, j = what.split()
    bits = sum(((8 * s + k) >> int(j) & 1) << k for k in range(8))
    return bits if name == "code" else bits ^ 0xFF


def read_of(bytes_by_site: list[int], differed: bool = False, no_operation: bool = False) -> int:
    """What PROBES reads when the sites hold these."""
    any_one = every_one = parity = 0
    for k in range(8):
        column = [b >> k & 1 for b in bytes_by_site]
        any_one |= int(any(column)) << k
        every_one |= int(all(column)) << k
        parity |= (sum(column) & 1) << k
    return int(differed) << 31 | int(no_operation) << 30 | parity << 16 | every_one << 8 | any_one


def bench(regs: Path) -> str:
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbench3b_"))
    c = subprocess.run(["iverilog", "-g2012", "-o", str(tmp / "b.vvp"), "-s", "tb_s3b", "-s", "glbl", str(PLD / "tb_s3b.v"), str(regs),
                        str(IMPORTED / "carrier_axi3_lite.v"), *map(str, MODELS)], capture_output=True, text=True)
    errors = [ln for ln in (c.stdout + c.stderr).splitlines() if "Choosing typ expression" not in ln]
    if c.returncode or errors:
        return "DID NOT COMPILE: " + " | ".join(errors[:5])
    return subprocess.run(["vvp", "-n", str(tmp / "b.vvp")], capture_output=True, text=True, timeout=600).stdout


def code(text: str) -> str:
    return "\n".join(ln.split("//")[0] for ln in text.splitlines())


_OUT: list[str] = []


def the_bench() -> str:
    """The bench of the design as it is, run once for the tests that read what it prints."""
    if not _OUT:
        _OUT.append(bench(PLD / "s3b_regs.v"))
    return _OUT[0]


# Register files that are not the design, each with one thing wrong: (what, the text, what it becomes, the check of the bench that says so)
BROKEN = (
    ("no write response", "                s_bvalid <= 1'b1;\n", "", "no write response"),
    ("no read data", "                s_rvalid <= 1'b1;\n", "", "no read data"),
    ("the probes are never loaded", "if (w_op == OP_DRIVE) drive <= 1'b1; else load <= 1'b1;", "if (w_op == OP_DRIVE) drive <= 1'b1;",
     "every probe of every site holds what the operation names for it"),
    ("a probe takes its neighbour's bit of the byte", "(op == OP_BYTE)   ? arg[k]   :", "(op == OP_BYTE)   ? arg[k ^ 1] :",
     "every probe of every site holds what the operation names for it"),
    ("a code takes another bit of the probe's number", "wire in_code = number[arg[3:0]];", "wire in_code = number[arg[3:0] ^ 4'd1];",
     "every probe of every site holds what the operation names for it"),
    ("the opposite of a code is the code", "(op == OP_CODE_N) ? !in_code :", "(op == OP_CODE_N) ? in_code :",
     "every probe of every site holds what the operation names for it"),
    ("the initial values are another byte of the word", "site_init = (s == SITE_AS_S3A) ? 8'h69 : x[7:0];", "site_init = (s == SITE_AS_S3A) ? 8'h69 : x[15:8];",
     "the probes hold their initial values while the reset is held"),
    ("the site of s3a is another", "parameter integer SITE_AS_S3A = 110", "parameter integer SITE_AS_S3A = 109",
     "the probes hold their initial values while the reset is held"),
    ("the kinds are moved by one site", "site_kind = (s == SITE_AS_S3A) ? 2'd0 : s % 4;", "site_kind = (s == SITE_AS_S3A) ? 2'd0 : (s + 1) % 4;", "DRIVE: PROBES reads zero"),
    ("a reset where a set should be", "FDSE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .S(drive));",
     "FDRE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .R(drive));", "DRIVE: PROBES reads zero"),
    ("a reset, which waits for the clock, where a clear should be", "FDCE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .CLR(drive));",
     "FDRE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .R(drive));", "DRIVE, in the middle of its clock"),
    ("a set, which waits for the clock, where a preset should be", "FDPE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .PRE(drive));",
     "FDSE #(.INIT(INIT[k])) ff (.Q(q[k]), .C(clk), .CE(load), .D(d[k]), .S(drive));", "DRIVE, in the middle of its clock"),
    ("the kinds are never driven", "if (w_op == OP_DRIVE) drive <= 1'b1; else load <= 1'b1;", "if (w_op != OP_DRIVE) load <= 1'b1;", "DRIVE: PROBES reads zero"),
    ("the probes are loaded while they are driven", "if (w_op == OP_DRIVE) drive <= 1'b1; else load <= 1'b1;", "if (w_op == OP_DRIVE) drive <= 1'b1; load <= 1'b1;",
     "the probes are loaded or driven, never both"),
    ("a capture is never raised", "R_CAPTURE: begin cap <= 1'b1;", "R_CAPTURE: begin", "one write of CAPTURE is one clock of CAP"),
    ("the capture stays high", "            cap   <= 1'b0;\n", "", "one write of CAPTURE is one clock of CAP"),
    ("an operation raises the capture", "op <= w_op; arg <= w_arg; operations <= operations + 16'd1;", "op <= w_op; arg <= w_arg; cap <= 1'b1; operations <= operations + 16'd1;",
     "CAP was not raised by any of it"),
    ("the stop does not stop", "            if (!stop) count <= count + 32'd1;", "            count <= count + 32'd1;", "the counter stands while the stop is set"),
    ("a capture is not counted", "cap <= 1'b1; captures <= captures + 16'd1;", "cap <= 1'b1;", "the design counted the capture"),
    ("an operation is not counted", "op <= w_op; arg <= w_arg; operations <= operations + 16'd1;", "op <= w_op; arg <= w_arg;", "256 operations counted"),
    ("what the operation was stays in its registers", "                op  <= 3'd0;\n                arg <= 8'd0;\n", "", "what an operation is, is zero in every clock but the first two"),
    ("the parity is something else", "assign parity[k]    = ^held;", "assign parity[k]    = |held;", "BYTE: one site holds a one where every site does, and the parity is even"),
    ("every site is one site", "assign every_one[k] = &held;", "assign every_one[k] = |held;", "PROBES reads what the initial values make it"),
    ("one site is every site", "assign any_one[k]   = |held;", "assign any_one[k]   = &held;", "PROBES reads what the initial values make it"),
    ("a probe that differs is never said", "            if (weigh && (|differs_at)) differed <= 1'b1;\n", "", "one probe held at one against an operation"),
    ("a site that differed stays said", "differs_at <= look ? site_differs : {N_SITES{1'b0}};", "if (look) differs_at <= site_differs;", "that site was said to differ for one clock"),
    ("a word that is no operation is never said", "end else no_operation <= 1'b1;", "end", "operation 5 is none"),
    ("bit 11 of the word is not looked at", "(s_wdata[31:11] == 21'd0)", "(s_wdata[31:12] == 20'd0)", "a word with bit 11 set is none"),
    ("a code of a bit no probe's number has", "(w_arg < CODE_BITS)", "(w_arg < 16)", "CODE of bit 11 is none"),
    ("an argument where none is taken", "((w_op == OP_INIT || w_op == OP_DRIVE) && (w_arg == 8'd0))", "(w_op == OP_INIT || w_op == OP_DRIVE)", "INIT with an argument is none"),
    ("a write is taken while an operation is in hand", "wire wr = s_awvalid && s_wvalid && !s_bvalid && !busy;", "wire wr = s_awvalid && s_wvalid && !s_bvalid;",
     "a write of CAPTURE right behind an operation waits for it"),
    ("a read is taken while an operation is in hand", "wire rd = s_arvalid && !s_rvalid && !busy;", "wire rd = s_arvalid && !s_rvalid;", "a read right behind DRIVE waits for it"),
    ("the weighing is not part of the operation in hand", "wire busy = load || drive || look || weigh;", "wire busy = load || drive || look;",
     "a write of CAPTURE right behind an operation waits for it"),
)


class TheBench(unittest.TestCase):
    def test_the_models_of_the_primitives_are_where_vivado_ships_them(self) -> None:
        for path in MODELS:
            self.assertTrue(path.is_file(), f"{path}: the bench needs Vivado's own model")

    def test_the_models_of_the_four_kinds_have_the_inputs_the_design_drives(self) -> None:
        """What section 43, point 3, rests on: the four are one flip-flop with four different fourth inputs."""
        for name, fourth in zip(KINDS, ("R", "S", "CLR", "PRE")):
            model = code((UNISIMS / f"{name}.v").read_text())
            ports = re.findall(r"^\s*(input|output)\s+(\w+)", model, re.M)
            self.assertEqual(sorted(ports), sorted([("output", "Q"), ("input", "C"), ("input", "CE"), ("input", "D"), ("input", fourth)]), name)

    def test_the_design_behind_the_front_does_what_its_description_says(self) -> None:
        out = the_bench()
        self.assertRegex(out, r"S3B BENCH PASS: \d{3,} checks", out[-600:])
        self.assertNotIn("FAIL", out)

    def test_what_every_site_holds_after_every_operation_is_what_this_file_reckons(self) -> None:
        """The bench holds the probes to its own reckoning, which was written by the hand that wrote the design. It also
        prints what every site holds — as loaded, after every code and its opposite, after the initial values are
        written back, and after the kinds are driven — and that is held here to a third reckoning, in another
        language."""
        table: dict[str, dict[int, int]] = {}
        for label, s, byte in re.findall(r"^HELD\s+(.+?)\s+(\d+)\s+([0-9a-f]{2})$", the_bench(), re.M):
            self.assertNotIn(int(s), table.setdefault(label, {}), f"{label}: site {s} printed twice")
            table[label][int(s)] = int(byte, 16)
        labels = ["loaded", "byte ff", "init", "drive"] + [f"{name} {j:02d}" for j in range(11) for name in ("code", "code_n")]
        self.assertEqual(sorted(table), sorted(labels))
        for label in labels:
            self.assertEqual(table[label], {s: held(label, s) for s in range(len(SITES))}, label)
        # and what tells the probes apart: over the 22 codes no two probes hold the same, and none the opposite of another's with the levels in
        series = {(s, k): tuple(table[f"{name} {j:02d}"][s] >> k & 1 for j in range(11) for name in ("code", "code_n")) for s in range(len(SITES)) for k in range(8)}
        self.assertEqual(len(set(series.values())), 8 * len(SITES))

    def test_a_register_file_that_is_not_the_design_fails_the_bench_and_does_not_stall_it(self) -> None:
        """The bench is what stands between a design that is wrong and a board run. Tried on copies of the register
        file, each with one thing wrong (BROKEN, above). Among them the three the design's own flag cannot see, because
        what the flag holds the probes to is made by the same lines that load them — a probe taking its neighbour's
        bit, a code taking another bit, an opposite that is none: the bench's own reckoning says so; and the two a
        read of the register cannot see — a reset where a clear should be, a set where a preset should be: the bench
        looks in the middle of the clock."""
        src = (PLD / "s3b_regs.v").read_text()
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbroken3b_"))
        files = []
        for n, (name, old, new, says) in enumerate(BROKEN):
            self.assertEqual(src.count(old), 1, name)
            (tmp / f"regs{n}.v").write_text(src.replace(old, new))
            files.append(tmp / f"regs{n}.v")
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            outs = list(pool.map(bench, files))
        for (name, old, new, says), out in zip(BROKEN, outs):
            with self.subTest(name):
                self.assertIn("S3B BENCH FAIL", out, name)
                self.assertIn(says, out, name)
                self.assertNotIn("did not come to its end", out, "every wait is bounded: the bench ends by itself")


class OneDescription(unittest.TestCase):
    """design.json is the description, and make_s3b.py makes it; everything else that states a fact of the design
    states the same."""

    def test_the_script_makes_the_three_files_as_they_are_in_git(self) -> None:
        m = maker()
        self.assertEqual(json.loads((PLD / "design.json").read_text()), json.loads(json.dumps(m.design())))
        self.assertEqual((PLD / "design.json").read_text(), json.dumps(m.design(), indent=1) + "\n")
        self.assertEqual((PLD / "s3b.xdc").read_text(), m.xdc())
        self.assertEqual((PLD / "placed.tcl").read_text(), m.placed())

    def test_the_registers_are_on_the_offsets_of_s3a_and_what_is_written_is_what_the_image_lets_a_run_write(self) -> None:
        header = (ROOT / "prober" / "sm.h").read_text()
        regs = (PLD / "s3b_regs.v").read_text()
        s3a = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())
        self.assertEqual(int(re.search(r"#define PL_BASE\s+0x([0-9A-Fa-f]+)u", header).group(1), 16), int(DESIGN["base"], 16))
        names = list(DESIGN["registers"])
        self.assertEqual(names, list(s3a["registers"]))
        for k, name in enumerate(names):
            self.assertEqual(DESIGN["registers"][name]["offset"], s3a["registers"][name]["offset"])
            self.assertEqual(int(DESIGN["registers"][name]["offset"], 16), 4 * k)
            self.assertRegex(regs, rf"R_{name} = 3'd{k}\b", name)
        self.assertIn(f"parameter [31:0] ID_WORD = 32'h{DESIGN['id'][2:6]}_{DESIGN['id'][6:]}", regs)
        self.assertEqual(DESIGN["id"], "0x53334231")
        self.assertEqual(bytes.fromhex(DESIGN["id"][2:]).decode(), "S3B1")
        self.assertNotIn(DESIGN["id"], (json.loads((ROOT / "pl" / d / "design.json").read_text())["id"] for d in ("s2a", "s2b", "s3a")))
        # the image's own bound on what any run may write (prober/sm.h): the four of stage 7 and the offset 0x18
        bound = sum(1 << int(re.search(rf"#define {n}\s+0x([0-9A-Fa-f]+)u", header).group(1), 16) for n in ("PL_SCRATCH", "PL_RAM_ADDR", "PL_RAM_DATA", "PL_SRL_ADDR", "PL_SRL_DATA"))
        written = [n for n in names if DESIGN["registers"][n]["write"] != "ignored"]
        self.assertEqual(sorted(written), ["CAPTURE", "PROBES", "SCRATCH", "STOP"], "as in s3a: no register more is written")
        for n in written:
            self.assertTrue(bound >> int(DESIGN["registers"][n]["offset"], 16) & 1, f"{n}: the image lets a run write it — no new image")

    def test_the_sites_are_those_of_section_42_in_its_numbering(self) -> None:
        sys.path.insert(0, str(ROOT / "pl" / "s2b"))
        import make_s2b
        at = DESIGN["probes"]["at"]
        self.assertEqual([a["site"] for a in at], list(range(222)))
        self.assertEqual([a["name"] for a in at], SITES)
        self.assertEqual(len(set(SITES)), 222)
        self.assertEqual(SLICEM[:110], make_s2b.sites(), "site 0 to 109: s2b's, in its order")
        i = len(make_s2b.OTHERS)
        self.assertEqual(SLICEM[110], f"SLICE_X{make_s2b.OTHERS[i % len(make_s2b.OTHERS)]}Y{(7 + 37 * i) % 100}", "site 110: the next term of s2b's rule")
        self.assertEqual(SLICEM[110], json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())["probes"]["site"], "and the one slice of s3a")
        for s in range(111):
            x, y = map(int, re.fullmatch(r"SLICE_X(\d+)Y(\d+)", SITES[s]).groups())
            self.assertEqual(SITES[111 + s], f"SLICE_X{x + 1}Y{y}", "site 111 + s: the next X at the row of site s")
            self.assertGreaterEqual(x, 10, "no site of a column numbered below 10")
        self.assertEqual([a["kind_of_site"] for a in at], ["SLICEM"] * 111 + ["SLICEL"] * 111)
        listed = {ln.strip() for ln in (ROOT / "pl" / "s2a" / "slicem_sites.txt").read_text().splitlines() if ln.startswith("SLICE_")}
        self.assertTrue(set(SLICEM) <= listed, "every SLICEM site is one of Vivado's list")
        self.assertFalse(set(SLICEL) & listed, "and none of the others is")
        self.assertEqual(BUILT["sites"], {name: ("SLICEM" if s < 111 else "SLICEL") for s, name in enumerate(SITES)}, "what Vivado said each site is, as the build recorded it")
        self.assertEqual(list(BUILT["sites"]), SITES)

    def test_the_kinds_are_by_the_site_s_number_and_the_kind_cannot_be_taken_for_the_kind_of_site(self) -> None:
        at = DESIGN["probes"]["at"]
        self.assertEqual([a["primitive"] for a in at], [kind(s) for s in range(222)])
        self.assertEqual(at[AS_S3A]["primitive"], "FDRE")
        self.assertEqual(at[221]["primitive"], "FDSE", "SLICE_X11Y77 takes its kind by the rule")
        count = lambda sites: [sum(1 for s in sites if kind(s) == k) for k in KINDS]  # noqa: E731
        self.assertEqual((count(range(111)), count(range(111, 222))), ([29, 28, 27, 27], [28, 28, 27, 28]), "section 42, point 2")
        self.assertFalse([s for s in range(111) if kind(s) == kind(111 + s)], "no SLICEL site is of the kind of the SLICEM site beside it")
        # numbered in turn, the kind would be the kind of site: the numbering that is not used
        self.assertEqual(({KINDS[2 * s % 4] for s in range(111)}, {KINDS[(2 * s + 1) % 4] for s in range(111)}), ({"FDRE", "FDCE"}, {"FDSE", "FDPE"}))
        # in the column X16 the kind is the row's remainder by four; the ten other SLICEM sites have it one more
        self.assertEqual({(int(SITES[s].split("Y")[1]) - KINDS.index(kind(s))) % 4 for s in range(100)}, {0})
        self.assertEqual({(int(SITES[s].split("Y")[1]) - KINDS.index(kind(s))) % 4 for s in range(100, 110)}, {3})

    def test_the_initial_values_are_a_rule_from_the_site_s_number_and_not_all_alike_in_any_site(self) -> None:
        at = DESIGN["probes"]["at"]
        self.assertEqual([int(a["init"], 16) for a in at], [init(s) for s in range(222)])
        self.assertEqual(int(at[AS_S3A]["init"], 16), int(json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())["probes"]["init"], 16))
        self.assertFalse([a["site"] for a in at if int(a["init"], 16) in (0x00, 0xFF)])
        self.assertEqual(read_of([init(s) for s in range(222)]), 0x001F00FF, "what PROBES reads as loaded")
        for s in range(222):
            self.assertEqual(at[s]["cells"], [f"regs/at[{s}].probe[{k}].is.ff" for k in range(8)])
        self.assertEqual((DESIGN["probes"]["count"], DESIGN["probes"]["sites"], DESIGN["probes"]["positions"], DESIGN["probes"]["code_bits"]), (1776, 222, POSITIONS, 11))
        self.assertEqual((1776 - 1).bit_length(), 11, "a probe's number has eleven bits")

    def test_the_probes_their_kinds_and_initial_values_and_the_capture_in_the_source(self) -> None:
        regs = code((PLD / "s3b_regs.v").read_text())
        self.assertIn("parameter integer N_SITES = 222", regs)
        self.assertIn("parameter integer SITE_AS_S3A = 110", regs)
        self.assertIn("site_init = (s == SITE_AS_S3A) ? 8'h69 : x[7:0];", regs)
        self.assertIn("x = init_of(s + 1);", regs)
        self.assertIn("site_kind = (s == SITE_AS_S3A) ? 2'd0 : s % 4;", regs)
        # the arithmetic is s2b's, line for line
        arithmetic = lambda text: re.search(r"function \[63:0\] init_of\(input integer n\);.*?endfunction", text, re.S).group(0)  # noqa: E731
        self.assertEqual(arithmetic(regs), arithmetic(code((ROOT / "pl" / "s2b" / "s2b_regs.v").read_text())))
        found = re.findall(r'if \(KIND == 2\'d(\d)\) begin : is\s+\(\* DONT_TOUCH = "yes" \*\) (\w+) #\(\.INIT\(INIT\[k\]\)\) ff '
                           r'\(\.Q\(q\[k\]\), \.C\(clk\), \.CE\(load\), \.D\(d\[k\]\), \.(\w+)\(drive\)\);', regs)
        self.assertEqual(found, [("0", "FDRE", "R"), ("1", "FDSE", "S"), ("2", "FDCE", "CLR")])
        self.assertRegex(regs, r'end else begin : is\s+\(\* DONT_TOUCH = "yes" \*\) FDPE #\(\.INIT\(INIT\[k\]\)\) ff \(\.Q\(q\[k\]\), \.C\(clk\), \.CE\(load\), \.D\(d\[k\]\), \.PRE\(drive\)\);')
        self.assertEqual([len(re.findall(rf"\b{k} #", regs)) for k in KINDS], [1, 1, 1, 1], "one instantiation a kind, in the one loop")
        self.assertIn("localparam [15:0] NUMBER = 8 * s + k;", regs)
        self.assertEqual(re.findall(r'\(\* DONT_TOUCH = "yes" \*\) CAPTUREE2 #\(\.ONESHOT\("(\w+)"\)\) (\w+) \(\.CAP\((\w+)\), \.CLK\((\w+)\)\);', regs), [("FALSE", "capture", "cap", "clk")])
        self.assertEqual(len(re.findall(r"\bCAPTUREE2\b", regs)), 1)
        self.assertEqual((DESIGN["capture"]["primitive"], DESIGN["capture"]["cell"], DESIGN["capture"]["oneshot"]), ("CAPTUREE2", "regs/capture", "FALSE"))
        self.assertEqual(re.findall(r"cap\s*<=\s*1'b1", regs), ["cap <= 1'b1"])
        self.assertIn("R_CAPTURE: begin cap <= 1'b1; captures <= captures + 16'd1; end", regs)

    def test_the_operations_and_what_probes_reads_in_the_source(self) -> None:
        regs = code((PLD / "s3b_regs.v").read_text())
        ops = DESIGN["operations"]["codes"]
        self.assertEqual(ops, {"BYTE": 0, "CODE": 1, "CODE_N": 2, "INIT": 3, "DRIVE": 4})
        self.assertIn("localparam [2:0] " + ", ".join(f"OP_{name} = 3'd{n}" for name, n in ops.items()) + ";", regs)
        self.assertIn("localparam integer CODE_BITS = 11;", regs)
        self.assertIn("wire [2:0]  w_op  = s_wdata[10:8];", regs)
        self.assertIn("wire [7:0]  w_arg = s_wdata[7:0];", regs)
        self.assertEqual(DESIGN["read_of_probes"], {"any_one": 0, "every_one": 8, "parity": 16, "no_operation": 30, "differed": 31})
        self.assertIn("R_PROBES:  s_rdata <= {differed, no_operation, 6'd0, parity, every_one, any_one};", regs)

    def test_nothing_but_the_probes_holds_what_the_probes_hold(self) -> None:
        """Section 42, point 3, as far as the source can show it. What is made from the probes — the three of the read,
        and whether a site differs — goes into the read data register, and into the flip-flops that say a site
        differed, and nowhere else; and those are set in the one clock of the look and are zero in every other. What
        the tools make of the source, the build holds: no flip-flop but those the source declares."""
        regs = code((PLD / "s3b_regs.v").read_text())
        for name in ("any_one", "every_one", "parity"):
            uses = [ln.strip() for ln in regs.splitlines() if re.search(rf"\b{name}\b", ln)]
            self.assertEqual(len(uses), 3, f"{name}: declared, made, read — {uses}")
            self.assertIn("R_PROBES:  s_rdata <= {differed, no_operation, 6'd0, parity, every_one, any_one};", uses)
        self.assertEqual([ln.strip() for ln in regs.splitlines() if re.search(r"\bsite_differs\b", ln)],
                         ["wire [N_SITES-1:0] site_differs;", "differs_at <= look ? site_differs : {N_SITES{1'b0}};", "assign site_differs[s] = (q != d);"])
        self.assertEqual(re.findall(r"differs_at\s*<=\s*[^;]+;", regs), ["differs_at   <= {N_SITES{1'b0}};", "differs_at <= look ? site_differs : {N_SITES{1'b0}};"])
        self.assertEqual([ln.strip() for ln in regs.splitlines() if re.search(r"\bq\b", ln) and "ff (" not in ln],
                         ["wire [7:0] q;", "assign site_differs[s] = (q != d);", "assign held[s] = at[s].q[k];"], "what the eight hold goes to those two places")
        # what the operation is: set by a write of PROBES, and gone at the end of the look
        self.assertEqual(re.findall(r"\b(?:op|arg)\s*<=\s*[^;]+;", regs), ["op           <= 3'd0;", "arg          <= 8'd0;", "op  <= 3'd0;", "arg <= 8'd0;", "op <= w_op;", "arg <= w_arg;"])
        self.assertRegex(regs, r"if \(look\) begin\s+op  <= 3'd0;\s+arg <= 8'd0;\s+end")
        self.assertIn("wire busy = load || drive || look || weigh;", regs)
        self.assertIn("wire wr = s_awvalid && s_wvalid && !s_bvalid && !busy;", regs)
        self.assertIn("wire rd = s_arvalid && !s_rvalid && !busy;", regs)

    def test_the_flip_flops_that_are_no_probes_are_those_the_source_declares(self) -> None:
        m = maker()
        regs = code((PLD / "s3b_regs.v").read_text())
        declared: dict[str, int] = {}
        for width, names in re.findall(r"\breg\s*(\[[^\]]+\])?\s*([\w, ]+);", regs):
            if "function" in names:
                continue
            bits = 1 if not width else {"[63:0]": 64, "[31:0]": 32, "[15:0]": 16, "[7:0]": 8, "[2:0]": 3, "[N_SITES-1:0]": 222}[width]
            for name in names.replace(" ", "").split(","):
                declared[name] = bits
        self.assertEqual(declared.pop("x"), 64)              # the variable of the function of the initial values: no register
        ports = re.findall(r"\boutput reg\s*(\[31:0\])?\s*(\w+)", regs)   # and the three of the ports
        self.assertEqual(ports, [("", "s_bvalid"), ("[31:0]", "s_rdata"), ("", "s_rvalid")])
        declared.update({name: 32 if width else 1 for width, name in ports})
        self.assertEqual(declared, dict(m.REGS), "every register of the register file, by its width")
        front = code((IMPORTED / "carrier_axi3_lite.v").read_text())
        for name, low, high in m.FRONT:
            self.assertRegex(front, rf"\breg\b[^;]*\b{'state' if name == 'FSM_sequential_state' else name}\b", name)
        cells = DESIGN["other_flip_flops"]["cells"]
        self.assertEqual(cells, m.others())
        self.assertEqual(len(cells), sum(dict(m.REGS).values()) + 49)
        self.assertEqual(len(cells), len(set(cells)))
        self.assertEqual(len(cells), 420)
        self.assertEqual(BUILT["flip_flops"], {"found": 1776 + 420, "probes": 1776, "others": 420}, "what the build found, after routing: the probes and these, and no other")

    def test_the_design_has_no_memory_but_flip_flops(self) -> None:
        regs = code((PLD / "s3b_regs.v").read_text())
        top = code((PLD / "s3b_top.v").read_text())
        for text in (regs, top):
            self.assertEqual(re.findall(r"\b(RAM\w+|SRL\w+|FIFO\w+|ROM\w+)\s+#", text), [])
        for text in (regs, top, code((IMPORTED / "carrier_axi3_lite.v").read_text())):
            self.assertFalse(re.findall(r"\b(?:reg|wire|logic)\b[^;\n]*\]\s*\w+\s*\[", text), "an array would be a memory nobody instantiated")
        self.assertEqual([m.group(0) for m in re.finditer(r"^\s*reg\b(?! \[63:0\] x;)", regs, re.M)], [], "every register of the register file is kept from becoming a shift register")
        self.assertIn("-no_srlextract", (PLD / "build_s3b.tcl").read_text())
        s2a_top = (ROOT / "pl" / "s2a" / "s2a_top.v").read_text()
        self.assertEqual(code(top).replace("s3b_", "s2a_"), code(s2a_top), "the top level is s2a's with the two names changed")

    def test_the_sites_and_the_positions_in_the_constraints_the_build_script_and_the_record(self) -> None:
        xdc = (PLD / "s3b.xdc").read_text()
        lines = re.findall(r"^set_property (BEL|LOC) (\S+) \[get_cells \{(\S+)\}\]", xdc, re.M)
        self.assertEqual(lines, [x for s in range(222) for k in range(8)
                                 for x in (("BEL", POSITIONS[k], f"regs/at[{s}].probe[{k}].is.ff"), ("LOC", SITES[s], f"regs/at[{s}].probe[{k}].is.ff"))],
                         "each probe: its position, and then the site — in that order")
        placed = (PLD / "placed.tcl").read_text()
        self.assertEqual(re.findall(r"^    (SLICE_X\d+Y\d+) (SLICE[ML])$", placed, re.M), [(n, "SLICEM" if s < 111 else "SLICEL") for s, n in enumerate(SITES)])
        table = re.findall(r"\{(regs/at\[\d+\]\.probe\[\d\]\.is\.ff)\} \{(\S+) (\w+) (\w+) ([01])\}", placed)
        want = [(f"regs/at[{s}].probe[{k}].is.ff", SITES[s], POSITIONS[k], kind(s), str(init(s) >> k & 1)) for s in range(222) for k in range(8)]
        self.assertEqual(table, want)
        self.assertEqual(BUILT["probes"], {c: {"site": site, "bel": bel, "primitive": prim, "init": int(i)} for c, site, bel, prim, i in want},
                         "where Vivado put each probe, what it is and its initial value, after routing")
        self.assertEqual(BUILT["flip_flop_positions_of_every_site"], sorted(POSITIONS), "Vivado's own list of every site's flip-flop positions: these eight")
        self.assertEqual(BUILT["capture"], {"cell": "regs/capture", "primitive": "CAPTUREE2", "oneshot": "FALSE"})

    def test_the_build_script_fails_unless_the_design_is_what_was_meant(self) -> None:
        tcl = (PLD / "build_s3b.tcl").read_text()
        for must in ('error "$name: [llength $found] sites of that name"', 'error "$name is a $is site, not a $kind site"',
                     'error "the design has memory primitives', 'error "the capture primitives of the design are not the one that was instantiated',
                     'error "$cell is a [get_property REF_NAME $c], not a [lindex $where 2]"',
                     'error "the flip-flops of the design are not those the source declares', 'error "the flip-flop positions of $name are',
                     'error "not as the constraints and the source have them', "net(s) not routed", 'error "timing is not met',
                     'if {$oneshot ne "FALSE"} { error "the capture primitive has ONESHOT $oneshot, not FALSE" }'):
            self.assertIn(must, tcl)
        self.assertEqual(tcl.count("check_made_of $placed $others"), 2, "before placement and again after routing")
        self.assertIn("if {$found ne $declared} {", tcl)
        self.assertIn("proc flip_flops {} {\n    set out {}\n    foreach c [leaves] { if {[regexp {^(FD|LD)} [get_property REF_NAME $c]]} { lappend out [get_property NAME $c] } }", tcl,
                      "every flip-flop and every latch of the design is counted, whatever its kind")
        self.assertLess(tcl.index('error "timing is not met'), tcl.index("write_bitstream"), "asked before the bitstream is written")
        self.assertLess(tcl.index('error "the capture primitive has ONESHOT'), tcl.index("write_bitstream"))
        self.assertIn("source $here/placed.tcl", tcl)

    def test_the_clock(self) -> None:
        self.assertIn(f"create_clock -period {DESIGN['clock']['constrained_period_ns']:.3f} ", (PLD / "s3b.xdc").read_text())
        self.assertEqual(float(BUILT["clock_period_ns"]), DESIGN["clock"]["constrained_period_ns"])
        self.assertEqual(DESIGN["clock"]["constrained_period_ns"], 10.0, "twice the clock of the board, as every design since s2a (docs/s2_plan.md, section 5)")
        self.assertGreaterEqual(BUILT["setup_slack_ns"], 0)
        self.assertGreaterEqual(BUILT["hold_slack_ns"], 0)


class TheRecordOfTheBuild(unittest.TestCase):
    def test_it_is_the_record_of_these_sources(self) -> None:
        self.assertEqual(sorted(BUILT["sources"]), sorted(["pl/s3b/s3b_top.v", "pl/s3b/s3b_regs.v", "imported/fabricmap/carrier_axi3_lite.v",
                                                           "pl/s3b/s3b.xdc", "pl/s3b/placed.tcl", "pl/s3b/build_s3b.tcl"]))
        for rel, digest in BUILT["sources"].items():
            self.assertEqual(sha(ROOT / rel), digest, f"{rel} has changed since the design was built: the record and the bitstream are of another source")
        self.assertEqual((BUILT["part"], BUILT["name"]), ("xc7z010clg400-1", DESIGN["name"]))

    def test_the_staged_bitstream_and_its_copy_in_git_are_the_one_the_record_names(self) -> None:
        d = next(x for x in stage_designs.designs() if x["name"] == "s3b.bit")
        self.assertEqual((d["sha256"], d["bytes"], d["record"]), (BUILT["bitstream"]["sha256"], BUILT["bitstream"]["bytes"], "pl/s3b/build.json"))
        self.assertEqual((sha(d["copy"]), d["copy"].stat().st_size), (d["sha256"], d["bytes"]), "the copy in git")
        self.assertEqual(d["copy"], ROOT / "evidence" / "s3_4_build_2026-12-02" / "s3b.bit")
        stage_designs.stage()
        self.assertEqual((sha(d["staged"]), d["staged"].stat().st_size), (d["sha256"], d["bytes"]), "what is staged")
        self.assertNotIn(d["sha256"], [x["sha256"] for x in stage_designs.designs() if x["name"] != "s3b.bit"])


class ClosedBook(unittest.TestCase):
    def test_the_design_s_directory_holds_these_files_and_no_other(self) -> None:
        self.assertEqual(sorted(p.name for p in PLD.iterdir() if p.name != "__pycache__"),
                         ["build.json", "build_s3b.tcl", "design.json", "make_s3b.py", "placed.tcl", "s3b.xdc", "s3b_regs.v", "s3b_top.v", "tb_s3b.v"])

    def test_vivado_is_asked_for_nothing_the_rule_excludes_but_the_kind_and_the_positions_of_the_sites(self) -> None:
        """No logic location file, no mask file, no readback file, no report, no checkpoint, no essential bits. What
        S3.4 asks of Vivado's model of the part (section 41): for each of the 222 sites, by its name, what kind of
        site it is and the names of its positions — and nothing of where anything lies."""
        text = "\n".join(ln.split("#")[0] if not ln.lstrip().startswith("puts") else ln for ln in (PLD / "build_s3b.tcl").read_text().splitlines())
        for forbidden in ("logic_location", "mask_file", "readback_file", "-bin_file", "essential", "report_", "write_checkpoint", "write_edif",
                          "write_verilog", "write_cfgmem", "get_tiles", "get_pips", "get_nodes", "get_wires", "get_site_pips", "RPM", "TILE",
                          "GRID", "ROW", "COLUMN", "INT_"):
            self.assertNotIn(forbidden, text, forbidden)
        self.assertEqual(re.findall(r"get_bels[^\n]*", text), ["get_bels -of_objects [get_sites $name]] {"])
        self.assertEqual(re.findall(r"get_sites[^\]]*", text), ["get_sites -quiet $name", "get_sites $name"], "a site is asked for by its name, and no list of sites is asked for")
        asked = sorted(set(re.findall(r"get_property (\w+)", text)))
        self.assertEqual(asked, ["BEL", "INIT", "LOC", "NAME", "ONESHOT", "PERIOD", "REF_NAME", "SITE_TYPE", "SLACK"],
                         "what is asked of a cell, a site, a position or a path: its name, where it was put, what it is")
        self.assertEqual(len(re.findall(r"\bwrite_bitstream\b", text)), 1)
        self.assertRegex((PLD / "build_s3b.tcl").read_text(), r"write_bitstream -force \$outdir/s3b\.bit\n")

    def test_nothing_in_the_design_names_the_database_or_a_frame_address(self) -> None:
        for path in PLD.iterdir():
            if path.is_dir():
                continue
            text = path.read_text()
            for w in ("prjxray", "segbits", "tilegrid", "baseaddr", "frame address"):
                self.assertNotIn(w.lower(), text.lower(), f"{path.name}: {w}")
            self.assertFalse(re.findall(r"\bFAR\b", text), f"{path.name}: the address register's name")
            self.assertFalse(re.findall(r"0x00[048c][0-9a-f]{5}\b", text, re.I), f"{path.name}: a number shaped like a frame address")


if __name__ == "__main__":
    unittest.main()
