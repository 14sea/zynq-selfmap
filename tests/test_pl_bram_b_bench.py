"""The probe design bram_b (pl/bram_b) in simulation — docs/bram_plan.md, sections 23 to 25.

That the design simulates as its description says, behind the AXI3 front that was copied, with Vivado's own model of
the block RAM of 18 Kb: a fill, a check through either port, the sweep, a word read alone through either port, a word
the host writes, the clock of the memories stopped, the record and the log of outputs that move — over four memories,
one of each width of port B, in passes of 32 words; that the memories whole read as loaded through either port; and
that a design that is not this one fails the bench, by the failure named here, and does not stall it."""
from __future__ import annotations

import re
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import scratch_dirs  # noqa: E402
from test_pl_bram_b import GLBL, PLD, REGS, bench, maker  # noqa: E402
from test_pl_s2a import UNISIMS  # noqa: E402

BROKEN = (
    # name, the text of the design, what it becomes, what the bench says first
    ('no write response', "                s_bvalid <= 1'b1;\n", '', 'no write response'),
    ('no read data', "                s_rvalid <= 1'b1;\n", '', 'no read data'),
    ("the die's number comes in the other way round", 'dna   <= {dna[55:0], dna_out};', 'dna   <= {dna_out, dna[56:1]};', 'the low bits of DNA_PORT'),
    ("the die's number is one bit short", "if (dna_n == 6'd56) dna_at <= D_DONE;", "if (dna_n == 6'd55) dna_at <= D_DONE;", 'the low bits of DNA_PORT'),
    ('a word read alone is the word before it', '                                e_index <= s_wdata[9:0];\n', "                                e_index <= s_wdata[9:0] - 10'd1;\n", 'a word as loaded is not content 24'),
    ('the parity bits are not read', "R_PARITY:    s_rdata <= {30'd0, one_r[17:16]};", "R_PARITY:    s_rdata <= 32'd0;", 'a word as loaded is not content 24'),
    ('a memory stays enabled through a word', "wire        reads_now  = (phase == 2'd0) &&", "wire        reads_now  = (phase != 2'd3) &&", 'a word read through WORD enabled a memory more than once, or not at all'),
    ('a half that is none is read', 'if (eng == E_IDLE && !command[15] && s_wdata[22:16] < N_HALVES) begin', 'if (eng == E_IDLE && !command[15]) begin', 'a half that is none changed DATA'),
    ('the parity bits are left out of the signature', "                                    signature <= {sig[26:0], sig[31:27]} + {16'd0, got[15:0]} + {30'd0, got[17:16]};", "                                    signature <= {sig[26:0], sig[31:27]} + {16'd0, got[15:0]};",
     'the signature as loaded is not that of content 24'),
    ('the signature does not turn', "                                sig <= {sig[26:0], sig[31:27]} + {16'd0, got[15:0]} + {30'd0, got[17:16]};", "                                sig <= sig + {16'd0, got[15:0]} + {30'd0, got[17:16]};",
     'the signature as loaded is not that of content 24'),
    ('the memories are loaded with another content', "p = word_of(6'd0, half, 16 * yy + j);", "p = word_of(6'd1, half, 16 * yy + j);", 'a word as loaded is not content 24'),
    ('the parity bits are loaded for the wrong words', "p = word_of(6'd0, half, 128 * yy + j);", "p = word_of(6'd0, half, 128 * yy + (j ^ 1));", 'a word as loaded is not content 24'),
    ('a check compares the data bits alone', "if (got != want) differ <= differ + 32'd1;", "if (got[15:0] != want[15:0]) differ <= differ + 32'd1;", 'the words that differ from another content'),
    ('a check compares the parity bits alone', "if (got != want) differ <= differ + 32'd1;", "if (got[17:16] != want[17:16]) differ <= differ + 32'd1;", 'the words that differ from another content'),
    ('a fill does not write the parity bits', '.DIADI(goes_in[15:0]), .DIPADIP(goes_in[17:16]),', ".DIADI(goes_in[15:0]), .DIPADIP(2'd0),", 'the signature of a content that was filled'),
    ('a fill leaves the last word of a memory', "wire        writes_now = (phase == 2'd3) && (eng == E_FILL || eng == E_PUT);", "wire        writes_now = (phase == 2'd3) && (eng == E_FILL || eng == E_PUT) && (e_index != LAST_ADDRESS);",
     'the signature of a content that was filled'),
    ('a check writes what it wants', "wire        writes_now = (phase == 2'd3) && (eng == E_FILL || eng == E_PUT);", "wire        writes_now = (phase == 2'd3) && (eng == E_FILL || eng == E_PUT || eng == E_CHECK);",
     'a check enabled a memory more or less than once a word'),
    ('the digits of the address are those of the half', "else if (e_j < 6'd15)       content = {18{e_index[e_j - 6'd5]}};", "else if (e_j < 6'd15)       content = {18{e_half[0]}};", 'the words of port B that differ from another content'),
    ('the digits of the half are zero', "else                        content = {18{e_half[e_j - 6'd15]}};", "else                        content = 18'd0;", 'the signature of a content that was filled'),
    ('a content there is none of is filled', 'if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS', 'if (eng == E_IDLE && !s_wdata[15] && !command[15]', 'a content that is none was filled'),
    ('a transfer is answered while a fill goes on', 'wire busy = (eng != E_IDLE && !sweeping) || (sweeping && ending);', 'wire busy = (eng != E_IDLE && !sweeping && eng != E_FILL) || (sweeping && ending);',
     'the signature of a content that was filled'),
    ('a transfer behind a fill is answered some edges late', 'wire busy = (eng != E_IDLE && !sweeping) || (sweeping && ending);', "wire busy = (eng != E_IDLE && !sweeping) || (sweeping && ending) || (count[6:0] != 7'd0);",
     'a read behind a fill was not answered just when the fill was done'),
    ('the sweep is not said to be going', "R_COMMAND:   s_rdata <= {15'd0, sweeping, command};", "R_COMMAND:   s_rdata <= {16'd0, command};", 'the sweep is not said to be going'),
    ('the sweep ends where it is told to', '                                if (!sweeping || ending) begin\n', "                                if (1'b1) begin\n", 'the sweep did not make three whole passes'),
    ('the passes are not counted', "if (sweeping) passes <= passes + 32'd1;", '', 'the sweep did not make three whole passes'),
    ('a fill is begun with the clock of the memories stopped', 'if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS', 'if (eng == E_IDLE && s_wdata[5:0] < N_CONTENTS', 'a memory was enabled while its clock was stopped'),
    ('the write that opens the clock begins a fill', 'if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[5:0] < N_CONTENTS', 'if (eng == E_IDLE && !s_wdata[15] && s_wdata[5:0] < N_CONTENTS', 'the write that opened the clock began a fill'),
    ('an output that moves is not said', "                moved <= 1'b1;\n", '', 'an output moved while nothing was enabled, and it is not said'),
    ('an output is said to move whenever a memory is read', 'cap   <= quiet7 && (unlike_a[scan] || unlike_b[scan]);', 'cap   <= (unlike_a[scan] || unlike_b[scan]);', 'a sweep that found nothing unlike counted an event'),
    ('what moved is never forgotten', "                                moved   <= 1'b0;\n", '', 'what moved is not forgotten when told'),
    ('port B is read at the bit before', '.ADDRBWRADDR({e_index, e_sub | LOW})', ".ADDRBWRADDR({e_index, (e_sub - 4'd1) | LOW})", 'a word of port B as loaded is not what the rule for widths gives'),
    ('a word of two bits is looked for where one of four begins', "2'd1:    want_b = {7'd0, want[{e_sub[3:1], 1'b0} +: 2]};", "2'd1:    want_b = {7'd0, want[{e_sub[3:2], 2'b00} +: 2]};", 'as loaded, a word of port B differs from content 24'),
    ('a word of four bits is held to the first four', "2'd2:    want_b = {5'd0, want[{e_sub[3:2], 2'b00} +: 4]};", "2'd2:    want_b = {5'd0, want[3:0]};", 'as loaded, a word of port B differs from content 24'),
    ('the parity bit of a word of nine is the other one', "default: want_b = {want[16 + e_sub[3]], want[{e_sub[3], 3'b000} +: 8]};", "default: want_b = {want[17 - e_sub[3]], want[{e_sub[3], 3'b000} +: 8]};",
     'as loaded, a word of port B differs from content 24'),
    ('the parity bit of port B is not read', "one_r <= {1'b0, got[8], 8'd0, got[7:0]};", "one_r <= {2'b00, 8'd0, got[7:0]};", 'a word of port B as loaded is not what the rule for widths gives'),
    ('a check through port B goes on a bit at a time whatever the width', "wire [4:0]  sub_step = (e_class == 2'd0) ? 5'd1 : (e_class == 2'd1) ? 5'd2 : (e_class == 2'd2) ? 5'd4 : 5'd8;", "wire [4:0]  sub_step = 5'd1;",
     'the signature through port B as loaded is not that of content 24'),
    ('a check through port B compares nothing', "if (got[8:0] != want_b) differ <= differ + 32'd1;", '', 'the words of port B that differ from another content'),
    ('the parity bit is left out of the signature of port B', "                                    signature <= {sig[26:0], sig[31:27]} + {23'd0, got[8:0]};", "                                    signature <= {sig[26:0], sig[31:27]} + {24'd0, got[7:0]};",
     'the signature through port B as loaded is not that of content 24'),
    ('a read through port A enables port B as well', 'assign en_b[g]   = at_half[g] && reads_b_now;', 'assign en_b[g]   = at_half[g] && (reads_b_now || reads_now);', 'a word read through WORD enabled a memory more than once, or not at all'),
    ('a word read alone is of the first memory', "at_half <= 128'd1 << s_wdata[22:16];", "at_half <= 128'd1;", 'a word as loaded is not content 24'),
    ('the machine does not go on to the next memory', "\n                                at_half <= last_word ? 128'd1 : {at_half[126:0], 1'b0};", '\n                                at_half <= at_half;',
     'the signature as loaded is not that of content 24'),
    ("the host's word is written to the word after", '                                e_index <= w_index;\n', "                                e_index <= w_index + 10'd1;\n", 'the word the host wrote is not there'),
    ("what the host writes is the content's word", 'wire [17:0] goes_in    = (eng == E_PUT) ? put : want;', 'wire [17:0] goes_in    = want;', 'the word the host wrote is not there'),
    ("the host's data bits are not taken", 'R_DATA:   put[15:0]  <= s_wdata[15:0];', 'R_DATA:   ;', 'the word the host wrote is not there'),
    ("the host's parity bits are not taken", 'R_PARITY: put[17:16] <= s_wdata[1:0];', 'R_PARITY: ;', 'the word the host wrote is not there'),
    ('a word is written with the clock of the memories stopped', 'if (eng == E_IDLE && !s_wdata[15] && !command[15] && s_wdata[11:8] == DO_PUT && w_half < N_HALVES) begin', 'if (eng == E_IDLE && s_wdata[11:8] == DO_PUT && w_half < N_HALVES) begin',
     "a memory was enabled for a word of the host's to a half that is none, or with the clock stopped"),
    ('what the sweep finds unlike is no event', "found   <= sweeping && (phase == 2'd3) && (got != want);", "found   <= 1'b0;", 'the sweep did not count an event for each word it found unlike'),
    ('the log has the address after the one the sweep asked', 'found_i <= e_index;', "found_i <= e_index + 10'd1;", 'the first entry of the log is not: the sweep, half 0, address 0, the word it got'),
    ('the log has what was wanted, not what was got', 'found_v <= got;', 'found_v <= want;', 'the first entry of the log is not: the sweep, half 0, address 0, the word it got'),
    ('the log goes on past its 64 entries', 'if (logged != LOG) begin', "if (1'b1) begin", 'the log does not hold the first 64 of more events'),
    ("an entry has the count of events, not the clock's", 'log_count[logged[5:0]] <= count;', 'log_count[logged[5:0]] <= events;', 'the entries of the log are not four edges of COUNT apart, as the words of the sweep are'),
    ('the record of port A is that of port B', "if (cap2_a) moved_a[cap2_h] <= 1'b1;", "if (cap2_b) moved_a[cap2_h] <= 1'b1;", 'the record does not say that port A of half 1 moved, and of no other'),
    ('the record names the half after', 'cap_h <= scan;', "cap_h <= scan + 7'd1;", 'the record does not say that port A of half 1 moved, and of no other'),
    ('what is held does not follow an output that moved', 'if (!quiet7 || (scan == h && (unlike_a[h] || unlike_b[h]))) held[h] <= {dout_b[h], dout_a[h]};', 'if (!quiet7) held[h] <= {dout_b[h], dout_a[h]};',
     'an output that moved, moved back, and one of port B are not three events'),
    ('the log is not emptied', "                                logged  <= 7'd0;\n", '', 'the log is not emptied when told'),
    ('the events are not forgotten', "                                events  <= 32'd0;\n", '', 'the events are not forgotten when told'),
    ('the record of port B is not forgotten', "                                moved_b <= 128'd0;\n", '', 'the record of port B is not forgotten when told'),
    ('an entry the log does not hold is read', 'if (l_there) begin', "if (1'b1) begin", 'an entry the log does not hold does not read zero'),
    ("the log's third word is its second", "2'd2:    s_rdata <= {5'd0, log_value[l_at]};", "2'd2:    s_rdata <= {log_what[l_at][19:17], 12'd0, log_what[l_at][16:0]};",
     'the first entry of the log is not: the sweep, half 0, address 0, the word it got'),
)


class TheBench(unittest.TestCase):
    def test_the_models_of_the_primitives_are_where_vivado_ships_them(self) -> None:
        for path in (UNISIMS / "RAMB18E1.v", UNISIMS / "DNA_PORT.v", GLBL):
            self.assertTrue(path.is_file(), f"{path}: the bench needs Vivado's own model")

    def test_the_design_behind_the_front_does_what_its_description_says(self) -> None:
        out = bench(PLD / "bram_b_regs.v")
        self.assertRegex(out, r"BRAM_B BENCH PASS: \d{3,} checks\n", out[-600:])
        self.assertNotIn("FAIL", out)

    def test_the_memories_whole_read_as_loaded_through_either_port(self) -> None:
        out = bench(PLD / "bram_b_regs.v", whole=True)
        self.assertRegex(out, r"BRAM_B BENCH PASS: \d{2,} checks, the memories whole\n", out[-600:])
        self.assertNotIn("FAIL", out)
        m = maker()
        header = (PLD / "bram_b_bench.vh").read_text()
        self.assertIn(f"WHOLE_SIG = 32'h{m.signature(m.every_word(24, 4)):08x}, WHOLE_SIG_B = 32'h{m.signature_b(m.every_word_b(24, 4)):08x};", header)
        self.assertIn(f"WHOLE_WORDS_B = {1024 * (16 + 8 + 4 + 2)};", header)

    def test_a_design_that_is_not_this_one_fails_the_bench_and_does_not_stall_it(self) -> None:
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbrokenbramb_"))
        for x, (name, old, new, _) in enumerate(BROKEN):
            self.assertEqual(REGS.count(old), 1, f"{name}: {old!r}")
            (tmp / f"changed{x}.v").write_text(REGS.replace(old, new))
        with ThreadPoolExecutor(max_workers=8) as pool:                 # each is a simulation of its own, and stops at its first failure
            outs = list(pool.map(lambda x: bench(tmp / f"changed{x}.v", first=True), range(len(BROKEN))))
        for (name, _, _, says), out in zip(BROKEN, outs):
            with self.subTest(name):
                self.assertIn("BRAM_B BENCH FAIL", out, out[-300:])
                self.assertEqual(re.findall(r"^FAIL at \d+: (.*)$", out, re.M)[:1], [says])
                self.assertNotIn("did not come to its end", out, "every wait is bounded: the bench ends by itself")
        self.assertEqual(len({name for name, *_ in BROKEN}), len(BROKEN))

    def test_a_design_whose_whole_memories_are_not_the_content_fails_the_whole_run(self) -> None:
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbrokenbramb_"))
        for x, (old, new, says) in enumerate((
                # sixteen words past the depth of the other run's passes, and none of those it reads one by one, loaded as another content's
                ("p = word_of(6'd0, half, 16 * yy + j);", "p = word_of((yy == 40) ? 6'd1 : 6'd0, half, 16 * yy + j);", "the signature of the whole memories as loaded is not that of content 24"),
                ("wire [4:0]  sub_step = (e_class == 2'd0) ? 5'd1 : (e_class == 2'd1) ? 5'd2 : (e_class == 2'd2) ? 5'd4 : 5'd8;",
                 "wire [4:0]  sub_step = (e_class == 2'd0) ? 5'd1 : (e_class == 2'd1) ? 5'd2 : (e_class == 2'd2) ? 5'd4 : (e_index[9] ? 5'd16 : 5'd8);",
                 "the signature of the whole memories through port B as loaded is not that of content 24"))):
            self.assertEqual(REGS.count(old), 1, old)
            (tmp / f"whole{x}.v").write_text(REGS.replace(old, new))
            out = bench(tmp / f"whole{x}.v", first=True, whole=True)
            self.assertEqual(re.findall(r"^FAIL at \d+: (.*)$", out, re.M)[:1], [says], out[-300:])
            self.assertRegex(bench(tmp / f"whole{x}.v"), r"BRAM_B BENCH PASS: \d{3,} checks\n", "the run with short passes does not see it: that is what the whole run is for")


if __name__ == "__main__":
    unittest.main()
