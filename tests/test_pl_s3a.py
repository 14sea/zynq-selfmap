"""The probe design s3a (pl/s3a) — docs/s3_plan.md, sections 6 and 17.

What can be held on the host: that the design simulates as its description says, behind the AXI3 front that was
copied — the probes, the stop, and one pulse on CAP for one write of CAPTURE; that the description, the source, the
constraints, the build script, the twin's model and the list of accesses say the same thing; that the record of the
build is the record of these sources and of the staged bitstream; and that nothing in the design's directory asks
Vivado for what the closed-book rule excludes — with the one thing S3.1 added to what is asked: the names of the
positions of one site."""
from __future__ import annotations

import hashlib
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

PLD = ROOT / "pl" / "s3a"
IMPORTED = ROOT / "imported" / "fabricmap"
# Vivado's simulation models of the primitives the design instantiates: behaviour, no position in configuration memory.
# The model of a flip-flop takes its start from Vivado's global module, which the bench has beside it.
UNISIMS = Path.home() / "Xilinx" / "2025.2" / "Vivado" / "data" / "verilog" / "src" / "unisims"
GLBL = UNISIMS.parent / "glbl.v"
DESIGN = json.loads((PLD / "design.json").read_text())
BUILT = json.loads((PLD / "build.json").read_text())
POSITIONS = ["AFF", "BFF", "CFF", "DFF", "A5FF", "B5FF", "C5FF", "D5FF"]   # probe 0 to probe 7, as the constraints have them


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bench(regs: Path) -> str:
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbench3_"))
    c = subprocess.run(["iverilog", "-g2012", "-o", str(tmp / "b.vvp"), "-s", "tb_s3a", "-s", "glbl", str(PLD / "tb_s3a.v"), str(regs),
                        str(IMPORTED / "carrier_axi3_lite.v"), str(UNISIMS / "FDRE.v"), str(UNISIMS / "CAPTUREE2.v"), str(GLBL)], capture_output=True, text=True)
    errors = [ln for ln in (c.stdout + c.stderr).splitlines() if "Choosing typ expression" not in ln]
    if c.returncode or errors:
        return "DID NOT COMPILE: " + " | ".join(errors[:5])
    return subprocess.run(["vvp", "-n", str(tmp / "b.vvp")], capture_output=True, text=True, timeout=600).stdout


def code(text: str) -> str:
    return "\n".join(ln.split("//")[0] for ln in text.splitlines())


class TheBench(unittest.TestCase):
    def test_the_models_of_the_primitives_are_where_vivado_ships_them(self) -> None:
        for path in (UNISIMS / "FDRE.v", UNISIMS / "CAPTUREE2.v", GLBL):
            self.assertTrue(path.is_file(), f"{path}: the bench needs Vivado's own model")

    def test_the_model_of_the_capture_primitive_has_two_inputs_and_no_output(self) -> None:
        """What the plan rests on (section 17): from the design's side nothing says that a capture stored anything."""
        model = code((UNISIMS / "CAPTUREE2.v").read_text())
        self.assertEqual(re.findall(r"^\s*(input|output|inout)\s+(\w+)", model, re.M), [("input", "CAP"), ("input", "CLK")])
        self.assertRegex(model, r'parameter ONESHOT = "TRUE"')

    def test_the_design_behind_the_front_does_what_its_description_says(self) -> None:
        out = bench(PLD / "s3a_regs.v")
        self.assertRegex(out, r"S3A BENCH PASS: \d{3,} checks", out[-600:])
        self.assertNotIn("FAIL", out)

    def test_a_register_file_that_is_not_the_design_fails_the_bench_and_does_not_stall_it(self) -> None:
        """The bench is what stands between a design that is wrong and a board run. Tried on copies of the register
        file, each with one thing wrong: no write response; no read data; the probes never loaded; a probe taking its
        neighbour's bit; other initial values; a capture that is never raised; one that is never lowered; one that a
        load of the probes raises too; a stop that does not stop; a capture that is not counted; the word written to
        the probes left in its register (the design as it was until 2026-11-30: eight flip-flops more that hold what
        the probes hold at every capture — the review of 9310b37, point 1; docs/s3_plan.md, section 21).

        Not among them, because behind this front it is the same design: a capture lowered when the write's response
        is taken instead of in the next clock. The copied front takes the register file's response in the clock after
        it is given, whatever the processor does (imported/fabricmap/carrier_axi3_lite.v: `m_bready` in its state of
        waiting), so the two cannot differ; tried 2026-11-29, with a master that lets the response wait five clocks —
        the bench has that write since, and the pulse is one clock there too."""
        src = (PLD / "s3a_regs.v").read_text()
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbroken3_"))
        for name, old, new, says in (
                ("no write response", "                s_bvalid <= 1'b1;\n", "", "no write response"),
                ("no read data", "                s_rvalid <= 1'b1;\n", "", "no read data"),
                ("the probes are never loaded", "probe_d <= s_wdata[7:0]; probe_ce <= 1'b1;", "probe_d <= s_wdata[7:0];", "the probes read back what was written"),
                ("probe 3 takes bit 2", ".D(probe_d[3])", ".D(probe_d[2])", "bit k of what was written is in probe k"),
                ("the probes' initial values are another word", "parameter [7:0]  PROBES_INIT = 8'h69", "parameter [7:0]  PROBES_INIT = 8'h68",
                 "the probes read their initial values before anything is written"),
                ("a capture is never raised", "R_CAPTURE: begin cap <= 1'b1;", "R_CAPTURE: begin", "one write of CAPTURE is one clock of CAP"),
                ("the capture stays high", "// one clock each, and only when asked\n            cap      <= 1'b0;\n",
                 "// one clock each, and only when asked\n", "one write of CAPTURE is one clock of CAP"),
                ("a load of the probes raises the capture", "probe_ce <= 1'b1; loads <= loads + 16'd1;", "probe_ce <= 1'b1; cap <= 1'b1; loads <= loads + 16'd1;",
                 "CAP was not raised by any of it"),
                ("the stop does not stop", "            if (!stop) count <= count + 32'd1;", "            count <= count + 32'd1;", "the counter stands while the stop is set"),
                ("a capture is not counted", "cap <= 1'b1; captures <= captures + 16'd1;", "cap <= 1'b1;", "the design counted the capture"),
                ("the word written to the probes stays in its register",
                 "            probe_d  <= 8'd0;                            // what was written: for the clock the probes take it in, and no longer\n", "",
                 "the data register is zero at every capture")):
            with self.subTest(name):
                self.assertEqual(src.count(old), 1, name)
                (tmp / "regs.v").write_text(src.replace(old, new))
                out = bench(tmp / "regs.v")
                self.assertIn("S3A BENCH FAIL", out, name)
                self.assertIn(says, out, name)
                self.assertNotIn("did not come to its end", out, "every wait is bounded: the bench ends by itself")


class OneDescription(unittest.TestCase):
    """design.json is the description; everything else that states a fact of the design states the same."""

    def test_the_registers_are_on_the_offsets_of_s2a_and_what_is_written_is_what_the_image_lets_a_run_write(self) -> None:
        header = (ROOT / "prober" / "sm.h").read_text()
        regs = (PLD / "s3a_regs.v").read_text()
        self.assertEqual(int(re.search(r"#define PL_BASE\s+0x([0-9A-Fa-f]+)u", header).group(1), 16), int(DESIGN["base"], 16))
        names = list(DESIGN["registers"])
        self.assertEqual(names, ["ID", "SCRATCH", "COUNT", "STOP", "PROBES", "NONE", "CAPTURE", "COUNTS"])
        for k, name in enumerate(names):
            self.assertEqual(int(DESIGN["registers"][name]["offset"], 16), 4 * k)
            self.assertRegex(regs, rf"R_{name} = 3'd{k}\b", name)
        self.assertIn(f"parameter [31:0] ID_WORD = 32'h{DESIGN['id'][2:6]}_{DESIGN['id'][6:]}", regs)
        self.assertEqual(DESIGN["id"], "0x53334131")
        self.assertEqual(bytes.fromhex(DESIGN["id"][2:]).decode(), "S3A1")
        self.assertNotIn(DESIGN["id"], (json.loads((ROOT / "pl" / d / "design.json").read_text())["id"] for d in ("s2a", "s2b")))
        # the image's own bound on what any run may write (prober/sm.h): the four of stage 7 and the offset 0x18
        bound = sum(1 << int(re.search(rf"#define {n}\s+0x([0-9A-Fa-f]+)u", header).group(1), 16) for n in ("PL_SCRATCH", "PL_RAM_ADDR", "PL_RAM_DATA", "PL_SRL_ADDR", "PL_SRL_DATA"))
        import s3_1_states
        written = s3_1_states.may_write(DESIGN)
        self.assertEqual(written, 1 << 0x0C | 1 << 0x10 | 1 << 0x18)
        self.assertEqual(written & ~bound, 0, "every register a run of S3.1 writes is one the image lets a run write")
        self.assertEqual(sorted(n for n in names if DESIGN["registers"][n]["write"] != "ignored"), ["CAPTURE", "PROBES", "SCRATCH", "STOP"])

    def test_the_probes_their_initial_values_and_the_capture_in_the_source(self) -> None:
        regs = code((PLD / "s3a_regs.v").read_text())
        probes = DESIGN["probes"]
        self.assertEqual((probes["primitive"], probes["count"], probes["init"]), ("FDRE", 8, "0x69"))
        self.assertIn("parameter [7:0]  PROBES_INIT = 8'h69", regs)
        found = re.findall(r'\(\* DONT_TOUCH = "yes" \*\) FDRE #\(\.INIT\(PROBES_INIT\[(\d)\]\)\) (\w+) \(\.Q\(probe_q\[(\d)\]\), \.C\(clk\), \.CE\(probe_ce\), \.D\(probe_d\[(\d)\]\), \.R\(1\'b0\)\);', regs)
        self.assertEqual(found, [(str(k), f"probe{k}", str(k), str(k)) for k in range(8)], "eight FDRE, probe k from bit k, one clock enable, no reset")
        self.assertEqual(len(re.findall(r"\bFDRE\b", regs)), 8)
        for k in range(8):
            cell = probes["cells"][str(k)]
            self.assertEqual((cell["cell"], cell["bel"], cell["init"]), (f"regs/probe{k}", POSITIONS[k], 0x69 >> k & 1), k)
        self.assertEqual(sum(probes["cells"][str(k)]["init"] for k in range(8)), 4, "four ones and four zeroes")
        self.assertEqual(re.findall(r'\(\* DONT_TOUCH = "yes" \*\) CAPTUREE2 #\(\.ONESHOT\("(\w+)"\)\) (\w+) \(\.CAP\((\w+)\), \.CLK\((\w+)\)\);', regs), [("FALSE", "capture", "cap", "clk")])
        self.assertEqual(len(re.findall(r"\bCAPTUREE2\b", regs)), 1)
        self.assertEqual((DESIGN["capture"]["primitive"], DESIGN["capture"]["cell"], DESIGN["capture"]["oneshot"]), ("CAPTUREE2", "regs/capture", "FALSE"))
        # CAP is raised in one place, by a write of CAPTURE, and lowered every clock
        self.assertEqual(re.findall(r"cap\s*<=\s*1'b1", regs), ["cap <= 1'b1"])
        self.assertIn("R_CAPTURE: begin cap <= 1'b1; captures <= captures + 16'd1; end", regs)
        self.assertEqual(len(re.findall(r"^            cap      <= 1'b0;", regs, re.M)), 2, "lowered by the reset, and in every clock that no write of CAPTURE is taken")
        # the word written to the probes: set in one place, and zero by the reset and in every clock that no write of PROBES is taken
        self.assertEqual(re.findall(r"probe_d\s*<=\s*[^;]+;", regs), ["probe_d  <= 8'd0;", "probe_d  <= 8'd0;", "probe_d <= s_wdata[7:0];"])
        self.assertEqual(len(re.findall(r"^            probe_d  <= 8'd0;", regs, re.M)), 2)
        self.assertLess(regs.index("            probe_d  <= 8'd0;", regs.index("end else begin")), regs.index("probe_d <= s_wdata[7:0];"), "the write comes after it, and wins")

    def test_the_design_has_no_memory_but_flip_flops(self) -> None:
        regs = code((PLD / "s3a_regs.v").read_text())
        top = code((PLD / "s3a_top.v").read_text())
        for text in (regs, top):
            self.assertEqual(re.findall(r"\b(RAM\w+|SRL\w+|FIFO\w+|ROM\w+)\s+#", text), [])
        for text in (regs, top, code((IMPORTED / "carrier_axi3_lite.v").read_text())):
            self.assertFalse(re.findall(r"\b(?:reg|wire|logic)\b[^;\n]*\]\s*\w+\s*\[", text), "an array would be a memory nobody instantiated")
        self.assertEqual([m for m in re.finditer(r"^\s*reg\b", regs, re.M)], [], "every register of the register file is kept from becoming a shift register")
        self.assertGreaterEqual(len(re.findall(r'\(\* shreg_extract = "no" \*\)\s*reg\b', regs)), 6)
        self.assertIn("-no_srlextract", (PLD / "build_s3a.tcl").read_text())
        # the top level is s2a's with the two names changed: the same hookup of the processor's port
        s2a_top = (ROOT / "pl" / "s2a" / "s2a_top.v").read_text()
        self.assertEqual(code(top).replace("s3a_", "s2a_"), code(s2a_top))

    def test_the_site_is_the_next_term_of_the_rule_of_s2b_and_s2_did_not_probe_it(self) -> None:
        sys.path.insert(0, str(ROOT / "pl" / "s2b"))
        import make_s2b
        i = len(make_s2b.OTHERS)                              # the term after the last one s2b took
        site = f"SLICE_X{make_s2b.OTHERS[i % len(make_s2b.OTHERS)]}Y{(7 + 37 * i) % 100}"
        self.assertEqual((site, DESIGN["probes"]["site"]), ("SLICE_X10Y77", "SLICE_X10Y77"))
        self.assertEqual(make_s2b.sites()[make_s2b.ROWS:], [f"SLICE_X{x}Y{(7 + 37 * k) % 100}" for k, x in enumerate(make_s2b.OTHERS)], "the rule, as s2b has it")
        sites = [ln.strip() for ln in (ROOT / "pl" / "s2a" / "slicem_sites.txt").read_text().splitlines() if ln.startswith("SLICE_")]
        self.assertIn(site, sites)
        self.assertGreaterEqual(int(re.match(r"SLICE_X(\d+)Y\d+$", site).group(1)), 10)
        s2a = json.loads((ROOT / "pl" / "s2a" / "design.json").read_text())
        probed = set(make_s2b.sites()) | {s2a["ram"]["site"], s2a["srl"]["site"]}
        self.assertNotIn(site, probed, "a row S2 did not probe")
        self.assertIn(int(re.match(r"SLICE_X(\d+)", site).group(1)), {int(re.match(r"SLICE_X(\d+)", s).group(1)) for s in probed}, "in a column S2 measured")

    def test_the_site_and_the_positions_in_the_constraints_the_build_script_and_the_record(self) -> None:
        xdc = (PLD / "s3a.xdc").read_text()
        tcl = (PLD / "build_s3a.tcl").read_text()
        site = DESIGN["probes"]["site"]
        lines = re.findall(r"^set_property (BEL|LOC) (\S+)\s+\[get_cells (\S+)\]", xdc, re.M)
        self.assertEqual(lines, [x for k in range(8) for x in (("BEL", POSITIONS[k], f"regs/probe{k}"), ("LOC", site, f"regs/probe{k}"))],
                         "each probe: its position, and then the site — in that order")
        self.assertIn(f"set site {site}\n", tcl)
        table = re.findall(r"(regs/probe\d) \{(\w+)\s+([01])\}", tcl)
        self.assertEqual(table, [(f"regs/probe{k}", POSITIONS[k], str(0x69 >> k & 1)) for k in range(8)])
        placed = BUILT["probes"]
        self.assertEqual(placed, {f"regs/probe{k}": {"site": site, "bel": POSITIONS[k], "primitive": "FDRE", "init": 0x69 >> k & 1} for k in range(8)})
        self.assertEqual(BUILT["flip_flop_positions_of_the_site"], sorted(POSITIONS), "Vivado's own list of that site's flip-flop positions: these eight")
        self.assertEqual(BUILT["capture"], {"cell": "regs/capture", "primitive": "CAPTUREE2", "oneshot": "FALSE"})

    def test_the_build_script_fails_unless_the_design_is_what_was_meant(self) -> None:
        tcl = (PLD / "build_s3a.tcl").read_text()
        for must in ('error "the design has memory primitives', 'error "the capture primitives of the design are not the one that was instantiated',
                     'error "$cell is a [get_property REF_NAME $c], not an FDRE"', 'error "the flip-flop positions of $site are',
                     'error "not as the constraints and the source have them', "net(s) not routed", 'error "timing is not met',
                     'if {$oneshot ne "FALSE"} { error "the capture primitive has ONESHOT $oneshot, not FALSE" }'):
            self.assertIn(must, tcl)
        self.assertEqual(tcl.count("check_made_of $placed"), 2, "before placement and again after routing")
        self.assertIn("if {[llength $positions] != 8 || $positions ne [lsort $wanted]}", tcl)
        self.assertLess(tcl.index('error "the capture primitive has ONESHOT'), tcl.index("write_bitstream"), "asked before the bitstream is written")
        self.assertEqual(tcl.count("get_property ONESHOT"), 1, "asked once, and what the record says is that answer")
        self.assertIn('\\"oneshot\\": \\"$oneshot\\"}', tcl)

    def test_the_twin_models_the_same_design(self) -> None:
        twin = (ROOT / "prober" / "twin_hal.c").read_text()
        self.assertIn(f"#define C_ID_WORD  {DESIGN['id']}u", twin)
        self.assertIn(f"#define C_PROBES_INIT {DESIGN['probes']['init']}u", twin)
        for name, define in (("STOP", "C_STOP"), ("PROBES", "C_PROBES"), ("NONE", "C_NONE"), ("CAPTURE", "C_CAPTURE"), ("COUNTS", "C_COUNTS")):
            self.assertEqual(int(re.search(rf"#define {define}\s+0x([0-9A-Fa-f]+)u", twin).group(1), 16), int(DESIGN["registers"][name]["offset"], 16), name)

    def test_the_clock(self) -> None:
        self.assertIn(f"create_clock -period {DESIGN['clock']['constrained_period_ns']:.3f} ", (PLD / "s3a.xdc").read_text())
        self.assertEqual(float(BUILT["clock_period_ns"]), DESIGN["clock"]["constrained_period_ns"])
        self.assertGreaterEqual(BUILT["setup_slack_ns"], 0)
        self.assertGreaterEqual(BUILT["hold_slack_ns"], 0)


class TheRecordOfTheBuild(unittest.TestCase):
    def test_it_is_the_record_of_these_sources(self) -> None:
        self.assertEqual(sorted(BUILT["sources"]), sorted(["pl/s3a/s3a_top.v", "pl/s3a/s3a_regs.v", "imported/fabricmap/carrier_axi3_lite.v",
                                                           "pl/s3a/s3a.xdc", "pl/s3a/build_s3a.tcl"]))
        for rel, digest in BUILT["sources"].items():
            self.assertEqual(sha(ROOT / rel), digest, f"{rel} has changed since the design was built: the record and the bitstream are of another source")
        self.assertEqual((BUILT["part"], BUILT["name"]), ("xc7z010clg400-1", DESIGN["name"]))

    def test_the_staged_bitstream_and_its_copy_in_git_are_the_one_the_record_names(self) -> None:
        d = next(x for x in stage_designs.designs() if x["name"] == "s3a.bit")
        self.assertEqual((d["sha256"], d["bytes"], d["record"]), (BUILT["bitstream"]["sha256"], BUILT["bitstream"]["bytes"], "pl/s3a/build.json"))
        self.assertEqual((sha(d["copy"]), d["copy"].stat().st_size), (d["sha256"], d["bytes"]), "the copy in git")
        self.assertEqual(d["copy"], ROOT / "evidence" / "s3_1_build_2026-11-30" / "s3a.bit")
        stage_designs.stage()
        self.assertEqual((sha(d["staged"]), d["staged"].stat().st_size), (d["sha256"], d["bytes"]), "what is staged")

    def test_the_sets_of_s3_1_load_that_bitstream(self) -> None:
        stage_designs.stage()
        subprocess.run([sys.executable, "-B", "-m", "unittest", "tests.test_prober_image"], cwd=ROOT, check=True, capture_output=True)
        for name in ("s3_1r", "s3_1c"):
            exp = json.loads((ROOT / "build" / "prober" / f"expected_{name}.json").read_text())
            self.assertEqual((exp["pl_design"]["sha256"], exp["pl_design"]["bytes"], exp["pl_design"]["file"], exp["pl_design"]["card_name"]),
                             (BUILT["bitstream"]["sha256"], BUILT["bitstream"]["bytes"], "build/pl/s3a.bit", "s3a.bit"), name)
            self.assertNotIn("frames", exp, "no frame has a known content with this design")


class ClosedBook(unittest.TestCase):
    def test_the_design_s_directory_holds_these_files_and_no_other(self) -> None:
        self.assertEqual(sorted(p.name for p in PLD.iterdir()),
                         ["build.json", "build_s3a.tcl", "design.json", "s3a.xdc", "s3a_regs.v", "s3a_top.v", "tb_s3a.v"])

    def test_vivado_is_asked_for_nothing_the_rule_excludes_but_the_positions_of_one_site(self) -> None:
        """No logic location file, no mask file, no readback file, no report, no checkpoint, no essential bits. What
        S3.1 added (point 4 of section 17): the build script asks Vivado's model of the part for the positions of the
        one site the probes are on — once, by name — and for nothing of where anything lies."""
        text = "\n".join(ln.split("#")[0] if not ln.lstrip().startswith("puts") else ln for ln in (PLD / "build_s3a.tcl").read_text().splitlines())
        for forbidden in ("logic_location", "mask_file", "readback_file", "-bin_file", "essential", "report_", "write_checkpoint", "write_edif",
                          "write_verilog", "write_cfgmem", "get_tiles", "get_pips", "get_nodes", "get_wires", "get_site_pips", "RPM", "TILE",
                          "GRID", "ROW", "COLUMN", "INT_"):
            self.assertNotIn(forbidden, text, forbidden)
        self.assertEqual(re.findall(r"get_bels[^\n]*", text), ["get_bels -of_objects [get_sites $site]] {"])
        self.assertEqual(re.findall(r"get_sites[^\]]*", text), ["get_sites $site"])
        asked = sorted(set(re.findall(r"get_property (\w+)", text)))
        self.assertEqual(asked, ["BEL", "INIT", "LOC", "NAME", "ONESHOT", "PERIOD", "REF_NAME", "SLACK"], "what is asked of a cell, a position or a path: its name, where it was put, what it is")
        self.assertEqual(len(re.findall(r"\bwrite_bitstream\b", text)), 1)
        self.assertRegex((PLD / "build_s3a.tcl").read_text(), r"write_bitstream -force \$outdir/s3a\.bit\n")

    def test_nothing_in_the_design_names_the_database_or_a_frame_address(self) -> None:
        for path in PLD.iterdir():
            text = path.read_text()
            for word in ("prjxray", "segbits", "tilegrid", "baseaddr", "frame address"):
                self.assertNotIn(word.lower(), text.lower(), f"{path.name}: {word}")
            self.assertFalse(re.findall(r"\bFAR\b", text), f"{path.name}: the address register's name")
            self.assertFalse(re.findall(r"0x00[048c][0-9a-f]{5}\b", text, re.I), f"{path.name}: a number shaped like a frame address")


if __name__ == "__main__":
    unittest.main()
