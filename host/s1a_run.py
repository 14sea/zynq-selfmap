#!/usr/bin/env python3
"""A board run of one stage: exactly what the host types into U-Boot, in order.

    s1a_run.py [--stage s1a|s1b0|s1b0b|s1b1|s1b1r|s1b2|rate*|dx*|s2_*|s3_*|s4_*] --dry-run         print the whole plan and exit; touches no serial port
    s1a_run.py [--stage s1a|s1b0|s1b0b|s1b1|s1b1r|s1b2|rate*|dx*|s2_*|s3_*|s4_*] --go --out DIR    run it (refuses unless the image on disk is the one tests fixed)

The stages share everything but the parameter block, the judge and the size of a record; the prober
image is the same and picks the stage from the parameter block.

Before `go` every step has a check and the first failure stops the run: nothing has been started.
After `go` the rule is the opposite — whatever the prober reported, clean or not, its result is
first sized from its own header, checksummed, saved to the card, pulled to the host and compared,
and only then judged. A run with anomalies or an interface stop is still archived whole.

The overall verdict is PASS only if the judge says PASS (which includes: the parameters the
prober echoed are the planned ones, and the gate readings fit), the card copy was confirmed and
read back with the board's checksum, the pulled copy has the board's checksum, the console line
and return code are the ones the result implies, and the live status afterwards still shows the
PL configured with no error bit.

The console loses characters now and then (a stretch of a reply is missing; on 2026-11-17 that was the dump of
the result header, and the run stopped there). A reply this script depends on and whose form is known — a dump of a
few words, a checksum — is therefore asked for again, a bounded number of times, when it is not whole; every
attempt is among the recorded steps and every reply that was not whole is listed. That holds before `go` and
after it, and for those two commands only: they change nothing on the board. A whole reply is taken as it is — a
value that is not the one wanted is a finding and is never asked for twice — and no command that does anything
(`go`, a write, a load, a save) is ever sent a second time, whatever came back.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import termios
import time
import traceback
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import check_word  # noqa: E402
import s1a_judge  # noqa: E402
import s1b0_judge  # noqa: E402
import s1b0b_judge  # noqa: E402
import s1b1_judge  # noqa: E402
import dx_judge  # noqa: E402
import s1b2_judge  # noqa: E402
import s1b2e_judge  # noqa: E402
import s2_0_judge  # noqa: E402
import s2_1_judge  # noqa: E402
import s2_2_judge  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3c_judge  # noqa: E402
import s2_3s_judge  # noqa: E402
import s2_4_states  # noqa: E402
import s2_4c_judge  # noqa: E402
import s2_4f_judge  # noqa: E402
import s2_4p_judge  # noqa: E402
import s2_4s_judge  # noqa: E402
import s2_5_states  # noqa: E402
import s2_5c_judge  # noqa: E402
import s2_5f_judge  # noqa: E402
import s2_5s_judge  # noqa: E402
import s2_3_states  # noqa: E402
import s3_1c_judge  # noqa: E402
import s3_1r_judge  # noqa: E402
import s3_2_judge  # noqa: E402
import s3_2_states  # noqa: E402
import s3_3_judge  # noqa: E402
import s3_3_states  # noqa: E402
import s3_4_states  # noqa: E402
import s3_4f_judge  # noqa: E402
import s3_4w_judge  # noqa: E402
import s4_0_judge  # noqa: E402
import s4_1a_judge  # noqa: E402
import s4_1b_judge  # noqa: E402
import s4_1c_judge  # noqa: E402
import s4_2a_judge  # noqa: E402
import s4_2b_judge  # noqa: E402
import s4_1_states  # noqa: E402
import s4_3_judge  # noqa: E402
import s4_3_states  # noqa: E402
import s4_4_judge  # noqa: E402
import s4_4_states  # noqa: E402
import s4_4c_judge  # noqa: E402
import s4_4c_states  # noqa: E402
import s4_4e_judge  # noqa: E402
import s4_4e_states  # noqa: E402
import s4_4es_judge  # noqa: E402
import s4_4es_states  # noqa: E402
import s4_b5_judge  # noqa: E402
import s4_b5_states  # noqa: E402
import s4_judge  # noqa: E402
import s5_4_judge  # noqa: E402
import s5_4_states  # noqa: E402
import s5_6_judge  # noqa: E402
import s5_6_states  # noqa: E402
import s5_5_judge  # noqa: E402
import s5_5_states  # noqa: E402
import s5_judge  # noqa: E402
import s5_states  # noqa: E402
import bram_judge  # noqa: E402
import bram_states  # noqa: E402
import bramb_judge  # noqa: E402
import bramb_states  # noqa: E402
import bramw_judge  # noqa: E402
import bramw_states  # noqa: E402
import s4_block3  # noqa: E402
import bramp_judge  # noqa: E402
import bramp_states  # noqa: E402
import bramr_judge  # noqa: E402

EXPECTED = ROOT / "build" / "prober" / "expected.json"
# S4: what earlier steps stored and a run of S4 is held to (docs/s4_plan.md, section 14)
REGISTERS_UNDER_S2A = ROOT / "evidence" / "s3_0b_17A6_2026-11-29" / "run" / "verdict.json"   # IDCODE, CTL0, STAT, COR0 as S3.0 read them under s2a
S2_3_CODE_RUN = ROOT / "evidence" / "s2_3_17A6_2026-11-23" / "run00" / "result.bin"         # whose first state S4.0 makes again
S4_0_VERDICT = ROOT / "evidence" / "s4_0_17A6" / "run" / "verdict.json"                     # where S4.0's run is stored, once it is made: COR1
STAGES = {"s1a": {"judge": s1a_judge, "expected": EXPECTED},
          "s1b0": {"judge": s1b0_judge, "expected": ROOT / "build" / "prober" / "expected_s1b0.json"},
          "s1b0b": {"judge": s1b0b_judge, "expected": ROOT / "build" / "prober" / "expected_s1b0b.json"},
          "s1b1": {"judge": s1b1_judge, "expected": ROOT / "build" / "prober" / "expected_s1b1.json"},
          # S1b.1 as it is to be run after 2026-11-15: the same parameter block with the wait that stores nothing while
          # a transfer runs (word 15). The set above waits as before and overflows the receive FIFO; it is kept as it was.
          "s1b1r": {"judge": s1b1_judge, "expected": ROOT / "build" / "prober" / "expected_s1b1r.json"},
          # S1b.2: one run of the chain along the row (docs/s1b_plan.md, section 25). The set is s1b1r's with the row as
          # the envelope; its starting address is given at run time (--start), see with_start() below.
          "s1b2": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b2.json"},
          # S1b.2b: the end of the row (section 29). Two fixed tables for the table-driven stage in its stage-5 form
          # with the quiet wait: reads of the pad and 0..3 frames at the last four addresses of the row, and column 55
          # again in reads of three frames. Judged by the judge of that stage, which here counts frames without a known
          # answer instead of holding them against the run.
          "s1b2e": {"judge": s1b2e_judge, "expected": ROOT / "build" / "prober" / "expected_s1b2e.json"},
          "s1b2c": {"judge": s1b2e_judge, "expected": ROOT / "build" / "prober" / "expected_s1b2c.json"},
          # S1b.3a (section 35): one run of the walk across the end of the row — s1b2's set with block type 0 whole as
          # the envelope and one standstill a pass allowed; the start is fixed (the last frame of the chain's last
          # accepted run). Judged as a run of a chain: it begins beyond the known frames.
          "s1b3a": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b3a.json"},
          # S1b.3 (section 38): one run of the chain over block type 0 — s1b3a's set with the starting address given at
          # run time (--start), as for s1b2.
          "s1b3": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b3.json"},
          # S1b.4a (section 46): one run of the walk into block type 1 — s1b3's set with the start fixed at the address
          # the device named after block type 0 and the envelope's upper end at the end of block type 1. Judged as a
          # run of a chain: it begins beyond the known frames.
          "s1b4a": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b4a.json"},
          # S1b.4 (section 49): one run of the chain over block type 1 — s1b4a's set, with the starting address given
          # at run time (--start), as for s1b2 and s1b3.
          "s1b4": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b4.json"},
          # S1b.5a (section 58): one run of the walk into block type 2 — s1b4a's set with the start fixed at the address
          # the device named after block type 1 and the envelope's upper end at the end of block type 2. Judged as a
          # run of a chain: it begins beyond the known frames.
          "s1b5a": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b5a.json"},
          # S1b.5 (section 62): one run of the chain over block type 2 — s1b5a's set, with the starting address given
          # at run time (--start), as for s1b2, s1b3 and s1b4.
          "s1b5": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b5.json"},
          # S1b.6a (section 65): one run of the walk at the address the device named after block type 2 — s1b5a's set
          # with the start fixed there and the envelope's upper end at the last address whose block type field is 3.
          # Judged as a run of a chain: it begins beyond the known frames.
          "s1b6a": {"judge": s1b2_judge, "expected": ROOT / "build" / "prober" / "expected_s1b6a.json"},
          # S2.0 (docs/s2_plan.md, section 6): one word of IDCODE, CTL0 and STAT read through PCAP, the carrier loaded
          # as in every run before it; the address register and the known frames as controls.
          "s2_0": {"judge": s2_0_judge, "expected": ROOT / "build" / "prober" / "expected_s2_0.json"},
          # S2.1 (section 7): the first access to user logic. The design loaded is s2a, not the carrier — its file, its
          # name on the card and its hash come from the set (which takes them from the record of the design's build) —
          # and what the judge holds the run to is the design's own facts, not the known frames. Before `go` the host
          # reads the four SLCR words and the design's identification register at the prompt (before_go).
          "s2_1": {"judge": s2_1_judge, "expected": ROOT / "build" / "prober" / "expected_s2_1.json", "known": ROOT / "pl" / "s2a" / "design.json"},
          # S3.0 (docs/s3_plan.md, sections 5 and 12): COR0 read through PCAP with IDCODE, CTL0 and STAT — s3_0 the set
          # of S2.0 with a fifth operation, the carrier loaded; s3_0b the set of S2.1 with a fourth, the design s2a
          # loaded. Their judges are S2.0's and S2.1's: which register an operation reads is the host's table.
          "s3_0": {"judge": s2_0_judge, "expected": ROOT / "build" / "prober" / "expected_s3_0.json"},
          "s3_0b": {"judge": s2_1_judge, "expected": ROOT / "build" / "prober" / "expected_s3_0b.json", "known": ROOT / "pl" / "s2a" / "design.json"},
          # S3.1 (docs/s3_plan.md, section 17): the third probe design, s3a — eight flip-flops and the capture primitive —
          # with the image as it is. s3_1r: the set of s3_0 word for word, with s3a loaded: the four registers under
          # this design, no access to it by the prober. The first access to the design is made at the prompt all the
          # same (before_go; the set says what must be read there, since stage 6 has no words for it). Under a design
          # of ours no frame has a known content: the judge holds every frame to its first reading.
          "s3_1r": {"judge": s3_1r_judge, "expected": ROOT / "build" / "prober" / "expected_s3_1r.json", "known": ROOT / "pl" / "s3a" / "design.json"},
          # s3_1c: the capture run — stage 9, five states, a capture in four of them, the reference frame read in each.
          # Both lists are the set's own, written with it; no plan is made at run time. The census is what the stage's
          # judge holds the list of reads and the address register to.
          "s3_1c": {"judge": s3_1c_judge, "expected": ROOT / "build" / "prober" / "expected_s3_1c.json", "known": ROOT / "pl" / "s3a" / "design.json",
                    "census": s2_2_shares.CENSUS},
          # S3.2 (docs/s3_plan.md, section 26): is flip-flop state seen in readback, and where — stage 9, the design
          # s3a, the image as it is. A run is of one share of the census's addresses of block type 0 (--share) in seven
          # states: as loaded, and six captures. Both lists are made at run time (with_plan below; s3_2_states.plan).
          # Its chain holds the first run to the CTL0 of S2.2's runs, under which the census's shares were read.
          "s3_2": {"judge": s3_2_judge, "expected": ROOT / "build" / "prober" / "expected_s3_2.json", "known": ROOT / "pl" / "s3a" / "design.json",
                   "census": s2_2_shares.CENSUS, "chain_before": s2_3_states.CHAIN_OF_S2_2},
          # S3.3 (docs/s3_plan.md, section 33): which of the eight is which probe — stage 9, the design s3a, the image
          # as it is, one run: as loaded, and every word of the probes captured twice, over the reads that deliver the
          # frames in which S3.2 found its places. Both lists are made at run time (with_plan below; s3_3_states.plan)
          # from the design, the census and what S3.2's chain wrote; the judge holds the run to the CTL0 of S3.2's runs.
          "s3_3": {"judge": s3_3_judge, "expected": ROOT / "build" / "prober" / "expected_s3_3.json", "known": ROOT / "pl" / "s3a" / "design.json",
                   "census": s2_2_shares.CENSUS, "candidates": s3_3_states.CANDIDATES, "chain_of_s3_2": s3_3_states.CHAIN_OF_S3_2},
          # S3.4 (docs/s3_plan.md, sections 41 to 45): other sites, the other slice, other kinds of flip-flop — stage 9
          # and the image as it is, with the fourth probe design, s3b: 222 sites of eight probes. s3_4f: a run of part 1,
          # one share of the census's addresses of block type 0 (--share) in S3.2's seven states. Its chain holds the
          # first run to the CTL0 of S2.2's runs, under which the census's shares were read.
          "s3_4f": {"judge": s3_4f_judge, "expected": ROOT / "build" / "prober" / "expected_s3_4f.json", "known": ROOT / "pl" / "s3b" / "design.json",
                    "census": s2_2_shares.CENSUS, "chain_before": s2_3_states.CHAIN_OF_S2_2},
          # s3_4w: a run of part 2 (--share), 71 states — as loaded, and every word of the probes captured twice — over
          # some of the reads that deliver the frames in which part 1 found its places, as many as the result has room
          # for. It reads over what part 1 found, as its chain writes it — until part 1 is stored there is no such run —
          # and its judge holds the run to the CTL0 of part 1's runs.
          "s3_4w": {"judge": s3_4w_judge, "expected": ROOT / "build" / "prober" / "expected_s3_4w.json", "known": ROOT / "pl" / "s3b" / "design.json",
                    "census": s2_2_shares.CENSUS, "candidates": s3_4_states.CANDIDATES, "chain_of_s3_4_part_1": s3_4_states.CHAIN_OF_PART_1},
          # S2.2 (section 19): one run of the chain that reads block type 0 in three states of the design's RAM. The set
          # has no list of reads of its own: a run is of one share of the census's addresses, given at run time
          # (--share), see with_share() below. What the judge holds the run to is the design's facts and the census.
          "s2_2": {"judge": s2_2_judge, "expected": ROOT / "build" / "prober" / "expected_s2_2.json", "known": ROOT / "pl" / "s2a" / "design.json",
                   "census": s2_2_shares.CENSUS},
          # S2.3 (section 29): which bit is which cell — stage 9, in two kinds of run. s2_3c: the code run, eighteen
          # states over the column in which S2.2 found its candidates. s2_3s: one of the four runs of the singles
          # (--share), sixty-six states over the reads that deliver the frames with candidates. Neither set has lists of
          # its own: the list of reads and the list of accesses are made at run time from the design, the census and
          # what S2.2 found (with_plan below; s2_3_states.plan). The two kinds have two layouts: the header of a
          # stage-9 result is as long as the run's list of accesses makes it.
          "s2_3c": {"judge": s2_3c_judge, "expected": ROOT / "build" / "prober" / "expected_s2_3c.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "candidates": s2_3_states.CANDIDATES, "chain_before": s2_3_states.CHAIN_OF_S2_2},
          "s2_3s": {"judge": s2_3s_judge, "expected": ROOT / "build" / "prober" / "expected_s2_3s.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "candidates": s2_3_states.CANDIDATES, "chain_before": s2_3_states.CHAIN_OF_S2_2},
          # S2.4 (sections 37 and 38): the shift registers — stage 9 again, with the image as it is. s2_4f: a run of
          # part 1, one share of the census's addresses of block type 0 (--share) in three states of the shift
          # registers. The lists are made at run time (with_plan below; s2_4_states.plan); the set's word of what the
          # run may write allows the shift, which no set of S2.3 does.
          "s2_4f": {"judge": s2_4f_judge, "expected": ROOT / "build" / "prober" / "expected_s2_4f.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "chain_before": s2_3_states.CHAIN_OF_S2_2, "ram_places": s2_3_states.CANDIDATES},
          # S2.4, part 2 (sections 37 to 41): which place is which output. s2_4c: the code run, seventeen states over the
          # column part 1 found the candidates in. s2_4s: one of the two runs of the singles (--share). s2_4p: the run of
          # the pairs, for bit 5 alone. All three read over what part 1 found, as its chain wrote it, and are told what
          # CTL0 read in its runs.
          **{name: {"judge": judge, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "candidates": s2_4_states.CANDIDATES, "chain_of_part_1": s2_4_states.CHAIN_OF_PART_1}
             for name, judge in (("s2_4c", s2_4c_judge), ("s2_4s", s2_4s_judge), ("s2_4p", s2_4p_judge))},
          # S2.5 (sections 45 and 46): other sites — stage 9 and the same image, with the second probe design, s2b: its
          # file, its hash, its identification word, its registers at the offsets of s2a. s2_5f: a run of part 1, one
          # share of the census's addresses of block type 0 (--share) in three states: as loaded, all one, all zero.
          "s2_5f": {"judge": s2_5f_judge, "expected": ROOT / "build" / "prober" / "expected_s2_5f.json", "known": ROOT / "pl" / "s2b" / "design.json",
                    "census": s2_2_shares.CENSUS, "chain_before": s2_3_states.CHAIN_OF_S2_2},
          # S2.5, part 2: which place is which cell. s2_5c: the code run, eighteen states over the reads that deliver the
          # frames in which part 1 found candidates. s2_5s: one of the sixteen runs of the singles (--share). Both read
          # over what part 1 found, as its chain writes it — until part 1 is stored there is no such run — and are told
          # what CTL0 read in its runs.
          **{name: {"judge": judge, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": ROOT / "pl" / "s2b" / "design.json",
                    "census": s2_2_shares.CENSUS, "candidates": s2_5_states.CANDIDATES, "chain_of_part_1": s2_5_states.CHAIN_OF_PART_1,
                    "part_1": s2_5_states.PART_1}
             for name, judge in (("s2_5c", s2_5c_judge), ("s2_5s", s2_5s_judge))},
          # not stages of the prober but two parameter sets for its stage 2, to count how many frame reads go by before
          # the receive FIFO overflows: 128 reads of one frame, and 128 reads of three frames, on the known frames
          "rate1": {"judge": s1b0_judge, "expected": ROOT / "build" / "prober" / "expected_rate1.json"},
          "rate3": {"judge": s1b0_judge, "expected": ROOT / "build" / "prober" / "expected_rate3.json"},
          # and one for its stage 3: 64 times the pair the walk makes at every frame — the pad alone, then the frame, at
          # the same address — because rate1 and rate3 ran clean where the walk overflowed
          "ratep": {"judge": s1b0b_judge, "expected": ROOT / "build" / "prober" / "expected_ratep.json"},
          # the same pairs at the first eight addresses the walk read (0xb80..0xb87), where it overflowed and the known
          # frames did not. Those frames have no known answer, so the judge will say so and fail the run: what is
          # wanted here is only how many records the prober gets through
          "ratew": {"judge": s1b0b_judge, "expected": ROOT / "build" / "prober" / "expected_ratew.json"},
          # ratew once through instead of eight times: after a fresh load every one of its frame reads is the first
          # read of that frame, as every read of the walk's first pass is
          "ratef": {"judge": s1b0b_judge, "expected": ROOT / "build" / "prober" / "expected_ratef.json"},
          # diagnostics: why does the walk overflow where stages 2 and 3 do not (docs/s1b_plan.md, section 17).
          # dxw*: the walk itself, kept to the 26 addresses already read, with 0, 6 or 8 more words of stack beneath its
          # reads. dxs*: the reads of the walk's first pass made by the stage-3 loop (stage 5), with 0, 10 or 18.
          # A trailing n or r (2026-11-15): the same set with the wait that stores nothing while a transfer runs (n: the
          # limit still loaded from the stack on every poll; r: registers only, no memory touched).
          **{name: {"judge": s1b1_judge, "expected": ROOT / "build" / "prober" / f"expected_{name}.json"} for name in ("dxw0", "dxw6", "dxw8", "dxw0n", "dxw0r")},
          **{name: {"judge": dx_judge, "expected": ROOT / "build" / "prober" / f"expected_{name}.json"} for name in ("dxs0", "dxs10", "dxs18", "dxs10n", "dxs10r")},
          # S4.0 (docs/s4_plan.md, section 14): the image that can write, run with no write — stage 10 over the column of
          # the RAM, one state, S2.3's first. The lists are the set's own, written with it. What its judge holds the run
          # to: the design's record, the census, what S2.3 and S2.4 stored, the registers S3.0 read under this design,
          # and the frames S2.3's code run stored for that state.
          "s4_0": {"judge": s4_0_judge, "expected": ROOT / "build" / "prober" / "expected_s4_0.json", "known": ROOT / "pl" / "s2a" / "design.json",
                   "census": s2_2_shares.CENSUS, "s4": s4_1_states.NONE},
          # S4.1 (section 14): the first write — one frame sent back as read. s4_1a, the RAM as loaded; s4_1b, the RAM set
          # by user logic first. Neither has a run until S4.0's result is stored: the word a write is held to for COR1 is
          # the word S4.0 read, filled into the block of parameters at run time (with_cor1 below).
          "s4_1a": {"judge": s4_1a_judge, "expected": ROOT / "build" / "prober" / "expected_s4_1a.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": s4_1_states.LOADED, "s4_0": S4_0_VERDICT},
          "s4_1b": {"judge": s4_1b_judge, "expected": ROOT / "build" / "prober" / "expected_s4_1b.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": s4_1_states.SET, "s4_0": S4_0_VERDICT},
          # s4_1c (section 22): as s4_1b with every cell of the RAM set, so that the frame sent back is not the frame
          # loaded — which s4_1b was meant to show and did not (section 20). Its judge holds the frames to S2.3's for
          # the RAM all zero and to S2.3's map.
          "s4_1c": {"judge": s4_1c_judge, "expected": ROOT / "build" / "prober" / "expected_s4_1c.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": s4_1_states.ONES, "s4_0": S4_0_VERDICT},
          # S4.2 (sections 24 and 25): one bit of the frame written turned over by a write, and turned back by a second.
          # s4_2a, the RAM as loaded and a cell that holds zero; s4_2b, every cell set by user logic and a cell that
          # holds one. Their judge holds the frames of every state to S2.3's for the RAM all zero and to S2.3's map.
          "s4_2a": {"judge": s4_2a_judge, "expected": ROOT / "build" / "prober" / "expected_s4_2a.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": s4_1_states.UP, "s4_0": S4_0_VERDICT},
          "s4_2b": {"judge": s4_2b_judge, "expected": ROOT / "build" / "prober" / "expected_s4_2b.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": s4_1_states.DOWN, "s4_0": S4_0_VERDICT},
          # S4.3 (sections 31 and 32): every cell of one word of one frame turned over by a write and turned back by a
          # second, one after the other — eight runs a part, two parts. s4_3u0 to s4_3u7, the RAM as loaded; s4_3d0 to
          # s4_3d7, every cell set by user logic first. All three lists of each are the set's own, written with it. What
          # their judge holds a run to is what S4.2's is held to, and where the address after the frame written lies in
          # another column, the frame S2.2 stored for that address (known_for below).
          **{name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": layout.KIND, "s4_3": layout.RUN, "s4_0": S4_0_VERDICT}
             for name, layout in s4_3_judge.SETS.items()},
          # S4.4a and S4.4b (sections 49 and 50): cells of the RAM turned over by writes and turned back, the RAM as
          # loaded. s4_4a0 to s4_4a7, the pass: two cells, and one share of block type 0 read before, with both
          # standing, and after. s4_4b, the four: the first set of four cells, turned over one after the other. All three
          # lists of each are the set's own, written with it. Their judge holds every frame a run reads to the frame
          # S2.2 stored for its address, and bit 5 to what the sets of four say (known_for below).
          **{name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": layout.KIND, "s4_4": layout.RUN, "s4_0": S4_0_VERDICT, "fours": s4_4_states.FOUND}
             for name, layout in s4_4_judge.SETS.items()},
          # S4.4c and S4.4d (sections 49 and 50): one place of the shift registers turned over by a write, the registers
          # shifted to all zero first. s4_4c1 to s4_4c4: the place turned back by a second write. s4_4d1 to s4_4d4: the
          # registers shifted once after the write, and then 32 times. All three lists of each are the set's own, written
          # with it. Their judge holds the base to the frames S2.4, part 1, stored with the registers all zero, and
          # says bit 5 by how far each frame read is from those (known_for below).
          **{name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": layout.KIND, "s4_4c": layout.RUN, "s4_0": S4_0_VERDICT}
             for name, layout in s4_4c_judge.SETS.items()},
          # S4.4e, round 1 (sections 63 and 64): every place of one word of one frame of the shift registers that reads
          # as it is, and has no other place of its cell in the two frames a write reads back, turned over by a write and
          # turned back by a second, one after the other — four runs a part, two parts. s4_4ez0 to s4_4ez3, the registers
          # shifted to all zero first; s4_4eo0 to s4_4eo3, to all one. All three lists of each are the set's own, written
          # with it. Their judge holds the base to the frames S2.4, part 1, stored with the registers at the part's
          # value, compares what each place did with what section 63 says beforehand, and says bit 5 by how far each
          # frame read is from the stored ones (known_for below).
          **{name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": layout.KIND, "s4_4e": layout.RUN, "s4_0": S4_0_VERDICT}
             for name, layout in s4_4e_judge.SETS.items()},
          # S4.4e, round 2 (sections 63 and 69): the places round 1 left, the registers shifted to all zero first. s4_4ez4
          # and s4_4ez5, the places that read as they are and have another place of their cell in the two frames a write
          # reads back; s4_4ez6 to s4_4ez9, the inverted places. The shape and the judge are round 1's; the write block is
          # of the second form — each write names the bits of the two frames that reading C is not held in.
          **{name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "s4": layout.KIND, "s4_4e2": layout.RUN, "s4_0": S4_0_VERDICT}
             for name, layout in s4_4e_judge.SETS_2.items()},
          # S4.4e, round 2, the part on the second frame (sections 68 and 69): one run of four writes under s2a with the
          # RAM as loaded. Two streams whose second frame has one cell of the RAM turned over; then the same cell turned
          # over and back as the first frame of its stream. Its write block is of the second form. Its judge holds the
          # first state to the frames S2.3 stored for the RAM all zero, and names what the two streams show.
          s4_4es_states.SET: {"judge": s4_4es_judge, "expected": ROOT / "build" / "prober" / f"expected_{s4_4es_states.SET}.json",
                              "known": ROOT / "pl" / "s2a" / "design.json", "census": s2_2_shares.CENSUS, "s4": s4_4es_judge.KIND,
                              "second_frame": True, "s4_0": S4_0_VERDICT},
          # The run of the fours (sections 45 and 46): where bit 5 of the status shows — stage 9, a run that only reads,
          # of the kind of S2.3's singles: forty states of the RAM, set through the design, over the reads that deliver
          # the frames with its cells. Both lists are made at run time (with_plan below; s4_b5_states.plan) from the
          # design, the census, what S2.2 found, S2.3's map and the sets the script of section 45 wrote. Its judge holds
          # the run to what S2.3's is held to and the frames to the map; bit 5 against the prediction is set down beside
          # the verdict and is no part of it.
          "s4_b5": {"judge": s4_b5_judge, "expected": ROOT / "build" / "prober" / "expected_s4_b5.json", "known": ROOT / "pl" / "s2a" / "design.json",
                    "census": s2_2_shares.CENSUS, "candidates": s2_3_states.CANDIDATES, "chain_before": s2_3_states.CHAIN_OF_S2_2,
                    "fours": s4_b5_states.FOUND},
          # S5.1 to S5.3 (docs/s5_plan.md, sections 4, 5 and 11): stage 9 and the image as it is, with the family s5a — a
          # set for each of its thirty-three members: the same parameters, another file. s5_zero, s5_one and s5_w16 read
          # all of block type 0, a share a run (--share); the others read once over the frames S5.1 found candidates
          # in, as its chain writes them — until S5.1 is stored there is no such run. All are told what CTL0 read in
          # the runs of S2.2, under which the census's shares were first read.
          **{s5_states.set_of(m): dict({"judge": s5_judge, "expected": ROOT / "build" / "prober" / f"expected_{s5_states.set_of(m)}.json",
                                        "known": s5_states.DESIGN, "census": s2_2_shares.CENSUS, "chain_before": s2_3_states.CHAIN_OF_S2_2, "member": m},
                                       **({"candidates": s5_states.CANDIDATES} if s5_states.kind_of(m) == s5_states.OVER else {}))
             for m in s5_states.MEMBERS},
          # S5.5 (docs/s5_plan.md, sections 6 and 16): stage 10 under s2b as loaded — one cell of each memory of three or
          # four sites turned over by a write and turned back by a second. All three lists of each are the set's own,
          # written with it. Their judge holds every frame to the one S2.5 read with the design as loaded (known_for below).
          **{name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": s5_5_states.DESIGN,
                    "census": s2_2_shares.CENSUS, "s5_5": layout.RUN, "s4_0": S4_0_VERDICT}
             for name, layout in s5_5_judge.SETS.items()},
          # S5.4 (docs/s5_plan.md, sections 5 and 19): stage 10 under the member w16 of s5a — cells of ordinary LUTs turned
          # over by a write and turned back by a second. All three lists of each are the set's own, written with it.
          # Their judge holds every frame to the one S5.3 read with that member, and bit 5 to the map of the check bits.
          **{name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": s5_4_states.DESIGN,
                    "census": s2_2_shares.CENSUS, "s5_4": layout.RUN, "s4_0": S4_0_VERDICT}
             for name, layout in s5_4_judge.SETS.items()},
          # S5.6 (docs/s5_plan.md, sections 21 and 22): stage 10 under the family s5b. Part 1, a set a member (s5_6_p0 to
          # s5_6_p5): no write, the member as loaded. Part 2, 24 sets (s5_6r0 to s5_6r23): sixteen LUTs of a member, each
          # turned over at address 0 by a write and turned back by a second. All three lists of each are the set's own,
          # written with it. No set, and nothing its judge is given, has what hangs on what in the design. The judge of
          # part 2 holds every frame to the one part 1 read with the same member: until part 1 is stored there is no such run.
          **{name: dict({"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": s5_6_states.DESIGN,
                         "census": s2_2_shares.CENSUS, "s5_6": layout.RUN, "s4_0": S4_0_VERDICT},
                        **({"s5_6_part_1": s5_6_judge.PART_1} if layout.KIND == s5_6_states.TURNS else {}))
             for name, layout in s5_6_judge.SETS.items()}}
# BRAM (docs/bram_plan.md, sections 4 and 11): stage 9 and the image as it is, under the design bram_a — a set for each
# run of each step (bram_1_0, ..., bram_2_00, ...): the same parameters and the same file, another plan. A step has
# sets for more runs than it may need; a set whose run the plan does not have has no run. BRAM.2 and BRAM.4 read over
# the frames BRAM.1 found candidates in, as its chain writes them — until BRAM.1 is stored there is no such run. All are
# told what CTL0 read in the runs of S2.2, to which their chain holds them.
STAGES.update({name: dict({"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": bram_states.DESIGN,
                           "census": s2_2_shares.CENSUS, "chain_before": s2_3_states.CHAIN_OF_S2_2, "bram": layout.KIND},
                          **({"candidates": bram_states.CANDIDATES} if layout.step in (2, 4) else {}))
               for name, layout in bram_judge.SETS.items()})
# BRAM.6 to BRAM.10 (docs/bram_plan.md, sections 23 to 25): the same under the design bram_b — a set for each run of each
# step (bram_6_0, ..., bram_7_00, ...). BRAM.7, BRAM.9 and BRAM.9s read over the frames BRAM.6 found candidates in, as its
# chain writes them; BRAM.10 over the words host/bramb_q.py writes from the table of BRAM.7, which has those frames in it.
STAGES.update({name: dict({"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": bramb_states.DESIGN,
                           "chain_before": s2_3_states.CHAIN_OF_S2_2, "census": s2_2_shares.CENSUS, "bram": layout.KIND},
                          **({"candidates": bramb_states.Q} if layout.step == 10 else {"candidates": bramb_states.CANDIDATES} if layout.step not in (6, 8) else {}))
               for name, layout in bramb_judge.SETS.items()})
# BRAM.12 to BRAM.14 (docs/bram_plan.md, sections 39 to 41): stage 10 under bram_b — a set for each run, with its three lists
# from host/bramw_states.py, made from the table of BRAM.7; a write is held to what S4.0 read of COR1, as every write since.
STAGES.update({name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": bramw_states.DESIGN,
                      "census": s2_2_shares.CENSUS, "bramw": layout.RUN, "s4_0": S4_0_VERDICT}
               for name, layout in bramw_judge.SETS.items()})
# BRAM.16, BRAM.17 and BRAM.14 made again (docs/bram_plan.md, sections 48 and 53): stage 10 under bram_b, the write block in its
# third form. The two sets of the search are made from the table and the frames the read side stored; the sets of the two
# steps after it are made from what the search found, and there are none until its chain has written that.
STAGES.update({name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": bramp_states.DESIGN,
                      "census": s2_2_shares.CENSUS, "bramp": layout.RUN, "s4_0": S4_0_VERDICT}
               for name, layout in bramp_judge.SETS.items() if layout.step == bramp_states.SEARCH or bramp_states.PLACES.is_file()})
# BRAM.18, the search made again (docs/bram_plan.md, sections 60 to 62): stage 10 under bram_b, the lists of host/bramr_states.py.
# A result is held to what the search's is held to — the table, the frames stored with the search's content, the registers.
# "taken": its two runs were made as an experiment and are taken by host/bramr_chain.py; this script makes none (see `main`).
STAGES.update({name: {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": bramp_states.DESIGN,
                      "census": s2_2_shares.CENSUS, "bramp": layout.RUN, "s4_0": S4_0_VERDICT, "taken": True}
               for name, layout in bramr_judge.SETS.items()})
IMAGE = ROOT / "build" / "prober" / "prober.bin"
PL = ROOT / "build" / "pl" / "carrier.bit"
KNOWN = ROOT / "data" / "known_frames_17A6.json"
PL_ADDR, IMG_ADDR, RES_ADDR, PAR_ADDR, SCRATCH_ADDR = 0x04000000, 0x02000000, 0x10000000, 0x10100000, 0x11000000
LIST_ADDR = 0x10180000                               # stage 8: where the prober looks for the list of reads (prober/sm.h)
ACC_ADDR = 0x10190000                                # stage 9: where it looks for the list of accesses to the design
WBLK_ADDR = 0x101E0000                               # stage 10: where it looks for the write block
PAR_WORDS = 32
MAX_RESULT_WORDS = max(m["judge"].HDR + m["judge"].MAX_RECORDS * m["judge"].REC for m in STAGES.values())
PL_CARD_NAME = "carrier.bit"
PIECE_WORDS = 2048                                   # the result is pulled over the console in pieces of this many words
MAX_PIECE_PULLS = 5                                  # attempts at one piece
MAX_READS = 5                                        # attempts at one short read-only reply (a dump of a few words, a checksum)


STARTS_AT_RUN_TIME = ("s1b2", "s1b3", "s1b4", "s1b5")  # the sets whose starting address is not fixed by the tests
P_FAR_LO, P_FAR_HI, P_START = 3, 4, 16               # words of the parameter block
P_STAGE, P_PL_LO, P_PL_ID, P_SLCR = 2, 24, 26, 28    # stage 7: the PL envelope's lower end, the identification word, four SLCR words
SHARES_AT_RUN_TIME = ("s2_2",)                       # the sets whose list of reads is a share of the census, given at run time
PLANS_AT_RUN_TIME = {"s2_3c": "code", "s2_3s": "singles"}   # the sets of S2.3: both lists are made at run time; a run of the singles is one of four (--share)
PLANS_AT_RUN_TIME["s2_4f"] = "find"                          # and of S2.4, part 1: a run is of one share of the census's addresses (--share)
PLANS_AT_RUN_TIME.update(s2_4c="code", s2_4s="singles", s2_4p="pairs")   # and part 2: a run of the singles is one of two (--share)
PLANNED_BY = {name: s2_4_states for name in ("s2_4f", "s2_4c", "s2_4s", "s2_4p")}   # which program makes the plan of a set, where it is not S2.3's
PLANS_AT_RUN_TIME.update(s2_5f="find", s2_5c="code", s2_5s="singles")    # S2.5: a run of part 1 is of one share, a run of the singles one of sixteen
PLANNED_BY.update({name: s2_5_states for name in ("s2_5f", "s2_5c", "s2_5s")})
PLANS_AT_RUN_TIME["s3_2"] = s3_2_states.KIND                 # S3.2: a run is of one share of the census's addresses (--share)
PLANNED_BY["s3_2"] = s3_2_states
PLANS_AT_RUN_TIME["s3_3"] = s3_3_states.KIND                 # S3.3: one run, over what S3.2 found
PLANNED_BY["s3_3"] = s3_3_states
PLANS_AT_RUN_TIME.update(s3_4f=s3_4_states.FIND, s3_4w=s3_4_states.WHICH)   # S3.4: a run of either part is one of several (--share)
PLANNED_BY.update(s3_4f=s3_4_states, s3_4w=s3_4_states)
PLANS_AT_RUN_TIME["s4_b5"] = s4_b5_states.KIND               # the run of the fours: one run
PLANNED_BY["s4_b5"] = s4_b5_states
PLANS_AT_RUN_TIME.update({s5_states.set_of(m): s5_states.kind_of(m) for m in s5_states.MEMBERS})   # S5: a member whole, a share a run; or over the candidates, one run
PLANNED_BY.update({s5_states.set_of(m): s5_states for m in s5_states.MEMBERS})
SINGLES_OF = {"s2_4s": "two", "s2_5s": "sixteen"}        # how many runs of the singles a step has, where it is not S2.3's four
ONE_OF_SEVERAL = {"find": "a run of part 1 is of one share of the census's addresses (--share)", "singles": "a run of the singles is one of four (--share)",
                  s3_4_states.WHICH: "a run of part 2 is of one share of the reads of part 1's places (--share)",
                  s5_states.WHOLE: "a run of a member that is read whole is of one share of the census's addresses (--share)"}
ONE_RUN = {"code": "the code run is one run", "pairs": "the run of the pairs is one run", s3_3_states.KIND: "the run of S3.3 is one run",
           s4_b5_states.KIND: "the run of the fours is one run", s5_states.OVER: "the run of a member over the candidates is one run"}
PLANS_AT_RUN_TIME.update({name: layout.KIND for name, layout in bram_judge.SETS.items()})   # BRAM: every run is a set of its own, and one run
PLANNED_BY.update({name: bram_states for name in bram_judge.SETS})
ONE_RUN.update({layout.KIND: f"{layout.KIND} is one run" for layout in bram_judge.SETS.values()})
PLANS_AT_RUN_TIME.update({name: layout.KIND for name, layout in bramb_judge.SETS.items()})   # BRAM.6 to BRAM.10: as BRAM.1 to BRAM.4
PLANNED_BY.update({name: bramb_states for name in bramb_judge.SETS})
ONE_RUN.update({layout.KIND: f"{layout.KIND} is one run" for layout in bramb_judge.SETS.values()})
P_ACC_N, P_PL_WRITE = 18, 19                         # stage 9: how many entries the list of accesses has; which registers the run may write
L2C_CTRL = 0xF8F02100                                # the control word of the L2 cache: bit 0, the cache is on (prober/sm.h)
P_STATES_N, P_LIST_N = 7, 16                         # stage 8: how many states, how many reads the list has
SLCR_GATES = ((0xF8000900, "LVL_SHFTR_EN"), (0xF8000240, "FPGA_RST_CTRL"), (0xF8000170, "FPGA0_CLK_CTRL"), (0xF800010C, "PLL_STATUS"))


def pl_file(exp: dict) -> Path:
    """The PL design a set is run with: the carrier, unless the set names another (S2.1 names s2a)."""
    return ROOT / exp["pl_design"]["file"] if "file" in exp["pl_design"] else PL


def pl_card_name(exp: dict) -> str:
    return exp["pl_design"].get("card_name", PL_CARD_NAME)


def known_for(stage: str) -> dict:
    """What the judge of a set holds its result to: the known frames, unless the set has facts of its own — and with
    them the census, for a set whose reads are made from it."""
    for what in ("candidates", "chain_of_part_1", "chain_of_s3_2", "chain_of_s3_4_part_1"):   # a set that reads over what the part before found has no run until that is stored
        if what in STAGES[stage] and not STAGES[stage][what].is_file():
            raise ValueError(f"{stage} is run over what the part before it found, and that is not stored ({STAGES[stage][what].relative_to(ROOT)})")
    part_1 = None
    if "part_1" in STAGES[stage]:                    # S2.5, part 2: whose memory a place is, is said by part 1 alone and cannot be tested by part 2 —
        import s2_5_chain                            # so what part 1's chain wrote is held to its stored runs, taken again from their raw words;
        part_1 = s2_5_chain.taken_again(STAGES[stage]["part_1"], STAGES[stage]["candidates"], STAGES[stage]["chain_of_part_1"])
        if part_1["why"]:                            # and what is used below is what was held, not either file opened a second time
            raise ValueError(f"{stage} is run over what part 1 found, and what is stored of part 1 does not stand ({STAGES[stage]['part_1']}): {part_1['why']}")
    known = json.loads(STAGES[stage].get("known", KNOWN).read_text())
    if "census" in STAGES[stage]:
        known = dict(known, census=json.loads(STAGES[stage]["census"].read_text()))
    if "member" in STAGES[stage]:                    # S5: which member of the family the set loads
        known = dict(known, member=STAGES[stage]["member"])
    if "candidates" in STAGES[stage]:                # S2.3: what S2.2 found, as its chain wrote it
        known = dict(known, candidates=part_1["candidates"] if part_1 else json.loads(STAGES[stage]["candidates"].read_text()))
    if "bram" in STAGES[stage]:                      # BRAM: which run of which step the set is
        known = dict(known, bram_run=STAGES[stage]["bram"])
    if "chain_before" in STAGES[stage]:              # and what CTL0 read in the runs that found it: the chain of S2.3 holds its code run to it
        known = dict(known, ctl0_in_s2_2=s2_3_states.ctl0_in_s2_2(json.loads(STAGES[stage]["chain_before"].read_text())))
    if "chain_of_part_1" in STAGES[stage]:           # S2.4, part 2: what CTL0 read in the runs of part 1, to which its chain holds the code run
        known = dict(known, ctl0_in_part_1=s2_3_states.ctl0_in_s2_2(part_1["chain"] if part_1 else json.loads(STAGES[stage]["chain_of_part_1"].read_text())))
    if "chain_of_s3_2" in STAGES[stage]:             # S3.3: what CTL0 read in the runs of S3.2, to which its judge holds the run
        known = dict(known, ctl0_in_s3_2=s3_3_states.ctl0_in_s3_2(json.loads(STAGES[stage]["chain_of_s3_2"].read_text())))
    if "chain_of_s3_4_part_1" in STAGES[stage]:      # S3.4, part 2: what CTL0 read in the runs of part 1, to which its judge holds the run
        known = dict(known, ctl0_in_part_1=s3_4_states.ctl0_in_part_1(json.loads(STAGES[stage]["chain_of_s3_4_part_1"].read_text())))
    if "fours" in STAGES[stage]:                     # the run of the fours: the sets as the script of section 45 wrote them, and S2.3's map
        for what in (STAGES[stage]["fours"], s4_b5_states.RAM_MAP):
            if not what.is_file():
                raise ValueError(f"{stage} is run over the sets of four and the map of the RAM, and {named(what)} is not stored")
        known = dict(known, fours=json.loads(STAGES[stage]["fours"].read_text()), ram_map=json.loads(s4_b5_states.RAM_MAP.read_text()))
    if "ram_places" in STAGES[stage]:                # S2.4: where the RAM's cells are, which no bit of the shift registers may be
        known = dict(known, ram_places=json.loads(STAGES[stage]["ram_places"].read_text()))
    if "s5_4" in STAGES[stage]:                      # S5.4: S5.2's table, every frame as S5.3 read it of the member, the map of the check bits, the registers of S3.0 and S4.0
        known = dict(known, table=json.loads(s5_4_states.TABLE.read_text()), as_loaded_in_s5_3=s5_4_judge.stored_as_loaded(s5_4_judge.READ_IN),
                     check_word=json.loads(check_word.MAP.read_text()),
                     registers_under_s2a=registers_read(json.loads(REGISTERS_UNDER_S2A.read_text()), ("IDCODE", "CTL0", "STAT", "COR0"), REGISTERS_UNDER_S2A),
                     cor1_in_s4_0=cor1_read(stage))
    if "bramw" in STAGES[stage]:                     # BRAM.12 to BRAM.14: the table of BRAM.7, every frame as the read side stored it with the run's content, the map of the check bits, the registers of S3.0 and S4.0
        frames = bramw_judge.stored_base(bramw_states.CONTENT[STAGES[stage]["bramw"][0]])
        known = dict(known, table=bramw_states.stored_table(known), as_stored=frames, check_word=json.loads(check_word.MAP.read_text()),
                     registers_under_s2a=registers_read(json.loads(REGISTERS_UNDER_S2A.read_text()), ("IDCODE", "CTL0", "STAT", "COR0"), REGISTERS_UNDER_S2A),
                     cor1_in_s4_0=cor1_read(stage))
    if "bramp" in STAGES[stage]:                     # the search and the two steps after it: as BRAM.12 to BRAM.14; for the two steps, what the search found
        frames = bramw_judge.stored_base(bramp_states.CONTENT[STAGES[stage]["bramp"][0]])
        known = dict(known, table=bramp_states.stored_table(known), as_stored=frames, check_word=json.loads(check_word.MAP.read_text()),
                     registers_under_s2a=registers_read(json.loads(REGISTERS_UNDER_S2A.read_text()), ("IDCODE", "CTL0", "STAT", "COR0"), REGISTERS_UNDER_S2A),
                     cor1_in_s4_0=cor1_read(stage))
        if STAGES[stage]["bramp"][0] != bramp_states.SEARCH:
            known = dict(known, places=bramp_states.stored_places())
    if "s5_6" in STAGES[stage]:                      # S5.6: S5.2's table, the map of the check bits, the registers of S3.0 and S4.0; for part 2, what part 1 stored
        known = dict(known, table=json.loads(s5_6_states.TABLE.read_text()), check_word=json.loads(check_word.MAP.read_text()),
                     registers_under_s2a=registers_read(json.loads(REGISTERS_UNDER_S2A.read_text()), ("IDCODE", "CTL0", "STAT", "COR0"), REGISTERS_UNDER_S2A),
                     cor1_in_s4_0=cor1_read(stage))
        if "s5_6_part_1" in STAGES[stage]:           # every frame as part 1 read it with the run's member; STAT, COR0 and the die's number as its run 0 read them
            part_1_of_s5_6 = STAGES[stage]["s5_6_part_1"]
            known = dict(known, as_loaded_in_part_1=s5_6_judge.stored_as_loaded(part_1_of_s5_6, s5_6_states.of_run(STAGES[stage]["s5_6"])[0]),
                         in_run_0_of_part_1=s5_6_judge.found_by_part_1(part_1_of_s5_6))
    if "s5_5" in STAGES[stage]:                      # S5.5: S2.5's map, every frame as S2.5 read it with the design as loaded, the registers of S3.0 and S4.0
        known = dict(known, ram_map=json.loads(s5_5_states.RAM_MAP.read_text()), as_loaded_in_s2_5=s5_5_judge.stored_as_loaded(s5_5_judge.LOADED_IN),
                     registers_under_s2a=registers_read(json.loads(REGISTERS_UNDER_S2A.read_text()), ("IDCODE", "CTL0", "STAT", "COR0"), REGISTERS_UNDER_S2A),
                     cor1_in_s4_0=cor1_read(stage))
    if "s4" in STAGES[stage]:                        # S4: what S2.3, S2.4 and S3.0 stored; for a run that writes, what S4.0 stored
        known = dict(known, ram_map=json.loads(s4_1_states.RAM_MAP.read_text()), srl_map=json.loads(s4_1_states.SRL_MAP.read_text()),
                     registers_under_s2a=registers_read(json.loads(REGISTERS_UNDER_S2A.read_text()), ("IDCODE", "CTL0", "STAT", "COR0"), REGISTERS_UNDER_S2A))
        if STAGES[stage]["s4"] in (s4_1_states.NONE, s4_1_states.ONES) + s4_1_states.FLIPS or "second_frame" in STAGES[stage]:   # the frames S2.3 stored for the RAM all zero
            known = dict(known, frames_of_s2_3_state_0=s4_judge.frames_of_state_0(s4_judge.load(S2_3_CODE_RUN)))
        if STAGES[stage]["s4"] != s4_1_states.NONE:
            known = dict(known, cor1_in_s4_0=cor1_read(stage))
        if "s4_3" in STAGES[stage]:                  # S4.3: where the address after the frame written is in another column, the frame S2.2 stored for it
            run = s4_3_states.runs(known["census"], known["ram_map"])[STAGES[stage]["s4_3"]]
            if run["column_after"] is not None:
                known = dict(known, frame_after_in_s2_2=s4_3_judge.stored_by_s2_2(s4_3_states.S2_2, run["next"]))
        if "s4_4" in STAGES[stage]:                  # S4.4a and S4.4b: every frame of block type 0 as the stored runs of S2.2 have it
            known = dict(known, frames_in_s2_2=s4_4_judge.stored_by_s2_2(s4_4_states.S2_2))
        if "s4_4c" in STAGES[stage]:                 # S4.4c and S4.4d: every frame of block type 0 as the stored runs of S2.4, part 1, have it with the registers all zero
            known = dict(known, frames_all_zero=s4_4c_judge.stored_all_zero(s4_4c_states.ALL_ZERO))
        if "s4_4e" in STAGES[stage] or "s4_4e2" in STAGES[stage]:   # S4.4e, both rounds: every frame of block type 0 as the stored runs of S2.4, part 1, have it with the registers all zero, and all one
            known = dict(known, frames_uniform=s4_4e_judge.stored_uniform(s4_4e_states.STORED))
    return known


def cor1_read(stage: str) -> str:
    """What COR1 read in S4.0, for a set that writes: no such run is made before that of S4.0 is stored, and passes."""
    if not STAGES[stage]["s4_0"].is_file():
        raise ValueError(f"{stage} writes, and no run that writes is made before S4.0's is stored ({named(STAGES[stage]['s4_0'])})")
    s4_0 = json.loads(STAGES[stage]["s4_0"].read_text())
    if not isinstance(s4_0, dict) or s4_0.get("verdict") != "PASS":
        raise ValueError(f"{stage} writes, and the stored verdict of S4.0 is not PASS")
    return registers_read(s4_0, ("COR1",), STAGES[stage]["s4_0"])["COR1"]


def named(path: Path) -> str:
    """A file as a message or a record names it: from the tree's root where it lies in the tree, whole where it does not."""
    return str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path)


def registers_read(verdict: dict, names: tuple, path: Path) -> dict:
    """From a stored verdict: the one value each of the named registers read, cleanly, every time. Anything else —
    a register not read, read with two values, a word that is no word — is refused: nothing of S4 is held to it."""
    regs = verdict.get("registers") if isinstance(verdict, dict) else None
    out = {}
    for name in names:
        entry = regs.get(name) if isinstance(regs, dict) else None
        value = entry.get("value") if isinstance(entry, dict) else None
        values = entry.get("values") if isinstance(entry, dict) else None
        if not isinstance(value, str) or not re.fullmatch(r"0x[0-9a-f]{8}", value) or not isinstance(values, dict) or list(values) != [value]:
            raise ValueError(f"the stored verdict {named(path)} does not have one value of {name}")
        out[name] = value
    return out


P_IDCODE, P_CTL0, P_COR1 = 21, 22, 23                # stage 10: the words a write is held to (prober/sm.h)


def with_cor1(stage: str, exp: dict, known: dict | None = None) -> dict:
    """The expected values of a set of S4 that writes, for a run: the word of the block of parameters that says what
    COR1 must read is what S4.0 read — the set as the tests write it has none, since no test can know it. A word with
    RBCRC_EN set is refused: no run that writes is made under it (docs/s4_plan.md, section 5)."""
    if "s4_0" not in STAGES.get(stage, {}):
        raise ValueError(f"{stage} is given no word for COR1 at run time")
    known = known if known is not None else known_for(stage)
    cor1 = int(known["cor1_in_s4_0"], 16)
    if cor1 >> 8 & 1:
        raise ValueError(f"COR1 as S4.0 read it ({cor1:#010x}) has RBCRC_EN set: no run that writes is made")
    if int(exp["params"][P_COR1], 16):
        raise ValueError(f"the set {stage} already names a word for COR1")
    params = list(exp["params"])
    params[P_COR1] = f"{cor1:08x}"
    return dict(exp, params=params, cor1={"word": f"{cor1:08x}", "from": named(STAGES[stage]["s4_0"])})


def set_of(stage: str) -> dict:
    """The set of a stage as a run is given it, where nothing but the stage says which run it is."""
    exp = json.loads(STAGES[stage]["expected"].read_text())
    return with_cor1(stage, exp) if "s4_0" in STAGES[stage] else exp


def planned_words(exp: dict) -> list[int]:
    """What a judge is given as the plan: the words of the parameter block, after them the list of reads of a set
    that has one, and after that the list of accesses of a set that has one."""
    return ([int(w, 16) for w in exp["params"]] + [int(w, 16) for w in exp.get("list", [])] + [int(w, 16) for w in exp.get("acc", [])]
            + [int(w, 16) for w in exp.get("wblk", [])])                # stage 10: and the write block of a run that writes


class Stop(Exception):
    pass


# What U-Boot prints when an access raises an exception in the processor, and what this board prints when it starts
# again (its console of 2026-11-19 after `reset`: the loader's line, then U-Boot's own, then a prompt — it does not
# wait at a countdown). The exception lines are U-Boot's as they are generally known; none has been seen on this board.
# A reply with one of these is not a reply that lost characters: what was loaded and configured before it is gone or
# in doubt, and the next command would be given to a board in another state. The names of the exceptions are looked
# for anywhere in a line (a dump may have begun its line before the access was made), the rest at a line's beginning.
# Anywhere in a line but in the text column of a dump: a whole line of `md.l` ends with one character for each byte
# it shows, and the bytes of a result are whatever the device holds — they may spell anything (dump_line()).
EXCEPTION = re.compile(r"data abort|prefetch abort|undefined instruction|software interrupt|Resetting CPU")
STARTED_AGAIN = re.compile(r"resetting \.\.\.|U-Boot SPL |Hit any key to stop autoboot")
BANNER = re.compile(r"U-Boot \d{4}\.\d{2}")       # the reply to `version` has this line, and no other reply has


def dump_line(ln: str) -> bool:
    """Whether `ln` is a whole line of U-Boot's `md.l`, to the character: the address and a colon, one to four words,
    blanks up to the column where the text begins, and of text one character for each byte — 47 characters and four
    more for each word. Every dump line in this board's console logs that the console did not damage has this form
    (4.8 million of them). A line that began as a dump and ends otherwise is not one."""
    m = re.match(r"[0-9a-f]{8}:((?: [0-9a-f]{8}){1,4})", ln)
    n = len(m.group(1)) // 9 if m else 0
    return bool(m) and len(ln) == 47 + 4 * n and ln[9 + 9 * n:47] == " " * (38 - 9 * n)


def restart_seen(cmd: str, text: str) -> str | None:
    """The first line of a reply that says U-Boot took an exception or the board started again; None if no line does.
    In the reply to `md.l` the whole lines of the dump are data and say nothing."""
    dump = cmd.split()[:1] == ["md.l"]
    for ln in text.splitlines():
        if dump and dump_line(ln):
            continue
        ln = ln.strip()
        if EXCEPTION.search(ln) or STARTED_AGAIN.match(ln) or (BANNER.match(ln) and cmd.split()[:1] != ["version"]):
            return ln
    return None


# What the serial line can raise under the run script, none of it a fault of the script: pyserial's SerialException and
# whatever the operating system says of a device that went away (OSError); the tty layer beneath pyserial, which
# raises an error of its own when a port that vanished is flushed (termios.error is not an OSError); and the
# program that sends a file, when it does not end in its time or cannot be run (subprocess: TimeoutExpired).
TRANSPORT = (OSError, termios.error, subprocess.SubprocessError)


def with_start(stage: str, exp: dict, start: int, came_from: str) -> dict:
    """The expected values of a set with its starting address replaced: the one word of a parameter block that may be
    given at run time, and only for a set made for it. The address must lie in the set's own envelope (the prober
    checks the same, and the guard holds every read to it). `came_from` says where the address was taken from; it
    goes into the run's record and changes nothing that is sent."""
    if stage not in STARTS_AT_RUN_TIME:
        raise ValueError(f"the starting address of {stage} is fixed")
    lo, hi = int(exp["params"][P_FAR_LO], 16), int(exp["params"][P_FAR_HI], 16)
    if not lo <= start <= hi:
        raise ValueError(f"{start:#010x} is outside the envelope {lo:#010x}..{hi:#010x} of {stage}")
    params = list(exp["params"])
    params[P_START] = f"{start:08x}"
    return dict(exp, params=params, chain={"start": f"{start:#010x}", "from": came_from})


def with_share(stage: str, exp: dict, share: int, census: dict | None = None, limit: int = s2_2_shares.LIST_MAX) -> dict:
    """The expected values of a set for one share of the census: the list of reads, the one word of the parameter
    block that counts them, and what follows from their number. Only for a set made for it. The shares are made from
    the census by s2_2_shares and by nothing else; which share a run is of goes into its record."""
    if stage not in SHARES_AT_RUN_TIME:
        raise ValueError(f"{stage} has no shares")
    every = s2_2_shares.shares(census if census is not None else json.loads(STAGES[stage]["census"].read_text()), limit)
    if not 0 <= share < len(every):
        raise ValueError(f"there are {len(every)} shares, 0 to {len(every) - 1}; {share} is none of them")
    reads = every[share]
    params = list(exp["params"])
    params[P_LIST_N] = f"{len(reads):08x}"
    form = STAGES[stage]["judge"]                    # the layout of the stage's result
    records = 4 + int(params[P_STATES_N], 16) * len(reads)
    return dict(exp, params=params, list=[f"{w:08x}" for w in s2_2_shares.list_words(reads)], records=records, result_words=form.HDR + records * form.REC,
                console=[f"SM{form.STAGE} start", f"SM{form.STAGE} end status=00000001 records={records:08x} anomalies=00000000 words={form.HDR + records * form.REC:08x}"],
                share={"index": share, "of": len(every), "reads": len(reads), "frames": sum(n for _, n in reads),
                       "first": f"{reads[0][0]:#010x}", "last": f"{reads[-1][0] + reads[-1][1] - 1:#010x}"})


def list_bytes(exp: dict) -> bytes:
    return b"".join(struct.pack("<I", int(w, 16)) for w in exp["list"])


def with_plan(stage: str, exp: dict, share: int | None, known: dict | None = None) -> dict:
    """The expected values of a set of S2.3 for one run: both lists, the words of the parameter block that count them
    and say what the run may write, and what follows from their numbers. The plan is made by s2_3_states from the
    design, the census and what S2.2 found, and by nothing else; which run it is goes into the record."""
    if stage not in PLANS_AT_RUN_TIME:
        raise ValueError(f"{stage} has no plan made at run time")
    kind = PLANS_AT_RUN_TIME[stage]
    if (share is None) != (kind in ONE_RUN):
        raise ValueError(ONE_RUN[kind] if kind in ONE_RUN else f"a run of the singles is one of {SINGLES_OF[stage]} (--share)" if stage in SINGLES_OF else ONE_OF_SEVERAL[kind])
    known = known if known is not None else known_for(stage)
    if stage in PLANNED_BY:
        plan = PLANNED_BY[stage].plan(kind, share, known, known["census"], known.get("candidates"))
    else:
        plan = s2_3_states.plan(kind, share, known, known["census"], known["candidates"])
    params = list(exp["params"])
    params[P_STATES_N] = f"{len(plan['states']):08x}"
    params[P_LIST_N] = f"{len(plan['reads']):08x}"
    params[P_ACC_N] = f"{len(plan['entries']):08x}"
    params[P_PL_WRITE] = f"{plan['may_write']:08x}"
    form = STAGES[stage]["judge"]
    records = 4 + len(plan["states"]) * len(plan["reads"])
    hdr = 64 + 16 + 2 * len(plan["log"])
    reads = plan["reads"]
    return dict(exp, params=params, list=[f"{w:08x}" for w in s2_2_shares.list_words(reads)],
                acc=[f"{w:08x}" for w in s2_3_states.acc_words(plan["entries"], known)], records=records, result_words=hdr + records * form.REC,
                console=[f"SM{form.STAGE} start", f"SM{form.STAGE} end status=00000001 records={records:08x} anomalies=00000000 words={hdr + records * form.REC:08x}"],
                plan={"kind": kind, "share": share, "states": len(plan["states"]), "entries": len(plan["entries"]), "accesses": len(plan["log"]),
                      "reads": len(reads), "frames": sum(n for _, n in reads), "first": f"{reads[0][0]:#010x}", "last": f"{reads[-1][0] + reads[-1][1] - 1:#010x}"})


def acc_bytes(exp: dict) -> bytes:
    return b"".join(struct.pack("<I", int(w, 16)) for w in exp["acc"])


def wblk_bytes(exp: dict) -> bytes:
    return b"".join(struct.pack("<I", int(w, 16)) for w in exp["wblk"])


def before_go(exp: dict, pl_bytes: int, pl_crc: str) -> list[dict]:
    """The fixed steps up to and including `go`."""
    p: list[dict] = []
    add = lambda what, cmd, check, **kw: p.append({"what": what, "cmd": cmd, "check": check, **kw})  # noqa: E731
    add("prompt", "version", "U-Boot answers")
    add("cache off (the verified run had it off; the prober refuses otherwise)", "dcache off", "prompt")
    add("cache state", "dcache", "says the data cache is OFF", expect=r"Data \(writethrough\) Cache is OFF")
    # BRAM.15 (docs/bram_plan.md, section 51.4): the control word of the L2 cache. The prober reads it itself and ends its run where the cache is on; it is read
    # here too, so that the console's record has the word, and a run over a cache that is on is not started.
    add("the L2 cache's control word (the cache must be off: the prober refuses otherwise)", f"md.l {L2C_CTRL:08x} 1", "bit 0 (the cache is on) clear", bit=(0, False))
    add("status before the PL load", "md.l f800700c 1", "recorded")
    add("clear the sticky PCFG_DONE bit so that the load is seen as an edge (as the verified run did)", "mw.l f800700c 00000004 1", "prompt")
    add("status after the clear", "md.l f800700c 1", "bit 2 clear", bit=(2, False))
    add(f"the PL design ({pl_bytes} bytes, sha256 {exp['pl_design']['sha256'][:8]}…) from the card; by YMODEM if the card does not have it",
        f"fatload mmc 0:1 {PL_ADDR:08x} {pl_card_name(exp)}", "U-Boot reports the same size", card_or_ymodem=str(pl_file(exp)), size=pl_bytes, timeout=60)
    add("the design in RAM is the file, whichever way it came", f"crc32 {PL_ADDR:08x} {pl_bytes:x}", f"crc32 {pl_crc}", crc=pl_crc)
    add("configure the PL", f"fpga loadb 0 {PL_ADDR:08x} {pl_bytes:x}", "no error", timeout=60)
    add("status after the load", "md.l f800700c 1", "bit 2 (PCFG_DONE) set", bit=(2, True))
    prompt = None
    if int(exp["params"][P_STAGE], 16) in (7, 8, 9, 10):
        # S2.1 and every stage after it that touches user logic: the first access to it is made here, at the prompt, where a design that does not answer costs
        # a power cycle and nothing else. Before it, the PS side of the PL as the prober itself will want it: the four
        # words the set carries. The prober runs in U-Boot's context and mapping, so this read is the read it will make.
        prompt = ([int(exp["params"][P_SLCR + k], 16) for k in range(len(SLCR_GATES))], int(exp["params"][P_PL_ID], 16), int(exp["params"][P_PL_LO], 16))
    elif "at_the_prompt" in exp:
        # S3.1, run 1: a design of ours under a stage that does not touch it. The same steps are made at the prompt — the
        # first access to a new design belongs here — and what they must read is the set's own word: stage 6 has no
        # place for it in the parameter block, whose unused words must be zero.
        prompt = ([int(w, 16) for w in exp["at_the_prompt"]["slcr"]], int(exp["at_the_prompt"]["id"], 16), int(exp["at_the_prompt"]["address"], 16))
        if len(prompt[0]) != len(SLCR_GATES):
            raise ValueError("the set does not name the four SLCR words that must be read at the prompt")
    if prompt:
        for (addr, name), want in zip(SLCR_GATES, prompt[0]):
            add(f"{name} is as recorded on this board", f"md.l {addr:08x} 1", f"reads {want:08x}", word=want)
        ident = prompt[1]
        add("THE FIRST ACCESS TO USER LOGIC: the design's identification register. If no prompt comes back, the design does not answer: power cycle",
            f"md.l {prompt[2]:08x} 1", f"reads {ident:08x}", word=ident)
    add("zero the parameter block", f"mw.l {PAR_ADDR:08x} 0 {PAR_WORDS:x}", "prompt")
    for i, w in enumerate(exp["params"]):
        if int(w, 16):
            add(f"parameter word {i}", f"mw.l {PAR_ADDR + 4 * i:08x} {w} 1", "prompt")
    par_crc = f"{zlib.crc32(b''.join(struct.pack('<I', int(w, 16)) for w in exp['params'])) & 0xFFFFFFFF:08x}"
    add("the parameter block is as intended", f"crc32 {PAR_ADDR:08x} {PAR_WORDS * 4:x}", f"crc32 {par_crc}", crc=par_crc)
    if "list" in exp:
        # S2.2: the list of reads, where the prober looks for it. It goes as a file, like the prober; what is in memory
        # afterwards is held to the list by its checksum, whichever way it came.
        raw = list_bytes(exp)
        list_crc = f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"
        add(f"send the list of reads ({len(exp['list'])} reads, {len(raw)} bytes) by YMODEM", f"loady {LIST_ADDR:08x}", "U-Boot reports the same size",
            ymodem=exp.get("list_file", "<the list, written beside the run's record>"), size=len(raw))
        add("the list in RAM is the list", f"crc32 {LIST_ADDR:08x} {len(raw):x}", f"crc32 {list_crc}", crc=list_crc)
    if "acc" in exp:
        # S2.3: the list of accesses to the design, where the prober looks for it — sent and held the same way.
        raw = acc_bytes(exp)
        acc_crc = f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"
        add(f"send the list of accesses ({len(exp['acc']) // 2} entries, {len(raw)} bytes) by YMODEM", f"loady {ACC_ADDR:08x}", "U-Boot reports the same size",
            ymodem=exp.get("acc_file", "<the list, written beside the run's record>"), size=len(raw))
        add("the list of accesses in RAM is the list", f"crc32 {ACC_ADDR:08x} {len(raw):x}", f"crc32 {acc_crc}", crc=acc_crc)
    if exp.get("wblk"):
        # S4: the write block of a run that writes — the addresses it may write, the places it may flip, the write list —
        # where the prober looks for it, sent and held the same way. A run with no write has none, and none is sent.
        raw = wblk_bytes(exp)
        wblk_crc = f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"
        # how many writes: the block's own count (prober/sm.h, WB_N_ENTRIES) — an entry has two words in the block's first form and five in its second
        add(f"send the write block ({int(exp['wblk'][31], 16)} write(s), {len(raw)} bytes) by YMODEM", f"loady {WBLK_ADDR:08x}", "U-Boot reports the same size",
            ymodem=exp.get("wblk_file", "<the block, written beside the run's record>"), size=len(raw))
        add("the write block in RAM is the block", f"crc32 {WBLK_ADDR:08x} {len(raw):x}", f"crc32 {wblk_crc}", crc=wblk_crc)
        if int(exp["wblk"][0], 16) == s4_block3.WBLK3_MAGIC:      # the third form (BRAM.15) has its count of entries behind its twenty-four places
            p[-2]["what"] = f"send the write block ({int(exp['wblk'][s4_block3.WB_N_ENTRIES], 16)} write(s), {len(raw)} bytes) by YMODEM"
    add("clear the result header", f"mw.l {RES_ADDR:08x} 0 40", "prompt")
    add(f"send the prober ({exp['image_bytes']} bytes) by YMODEM", f"loady {IMG_ADDR:08x}", "U-Boot reports the same size",
        ymodem=str(IMAGE), size=exp["image_bytes"])
    add("the prober in RAM is the checked image", f"crc32 {IMG_ADDR:08x} {exp['image_bytes']:x}", f"crc32 {exp['image_crc32']}", crc=exp["image_crc32"])
    add("RUN", f"go {IMG_ADDR:08x}", "a prompt afterwards; the console lines and return code are recorded, not required", go=True, timeout=60)
    return p


AFTER_GO = [
    (f"md.l {RES_ADDR:08x} 40", "the result header", "magic and version; gives the record count N and the record size (any known layout is saved whole)"),
    (f"crc32 {RES_ADDR:08x} <4*(64+266*N)>", "the result checksum on the board", "recorded"),
    (f"fatwrite mmc 0:1 {RES_ADDR:08x} <name>.bin <bytes>", "save the result to the card under a name unique to this run", "'<bytes> bytes written'"),
    (f"fatload mmc 0:1 {0x11000000:08x} <name>.bin", "read the card copy back to a scratch address", "'<bytes> bytes read'"),
    (f"crc32 {0x11000000:08x} <bytes>", "the card copy is the result", "the board's crc32 of the result"),
    (f"crc32 / md.l {RES_ADDR:08x}+… <64+266*N>", f"pull the result over the console in pieces of {PIECE_WORDS} words: the board's crc32 of a piece, then the piece",
     "each piece has the board's crc32 of it; the whole has the board's crc32 of the result"),
    ("md.l f800700c 1", "status afterwards", "bit 2 (PCFG_DONE) set and no error bit"),
    (f"crc32 {IMG_ADDR:08x} <image bytes>", "the prober image in RAM after the run", "still the checked image"),
    ("version", "U-Boot still answers", "U-Boot answers"),
]


def md_words(text: str) -> list[int]:
    words: list[int] = []
    for line in text.splitlines():
        m = re.match(r"^([0-9a-f]{8}):((?: [0-9a-f]{8}){1,4})", line.strip())
        if m:
            words += [int(x, 16) for x in m.group(2).split()]
    return words


def whole(cmd: str, text: str):
    """What the reply to a read-only command says, if the reply is whole; None if it is not.

    `md.l A N`: the N words, if the reply has every line of that dump — each at its address, with its four words (the
    last with what is left) — and no other line of a dump. `crc32 A B`: the checksum, if the reply has U-Boot's line
    for exactly that range. A reply that lost a stretch of characters lacks a line, or a line lacks a word, or the
    line that follows is not at the next address: it is not whole. Whether a whole reply says what was hoped for is
    not asked here.

    These two are the only commands whose reply may be asked for a second time (`read` in execute()); any other is an
    error here, so that none becomes one by being passed in."""
    w = cmd.split()
    if len(w) == 3 and w[0] == "md.l":
        a, n = int(w[1], 16), int(w[2], 16)
        lines = [(int(m.group(1), 16), [int(x, 16) for x in m.group(2).split()])
                 for m in (re.match(r"^([0-9a-f]{8}):((?: [0-9a-f]{8}){1,4})(?=\s|$)", ln.strip()) for ln in text.splitlines()) if m]
        if [(at, len(ws)) for at, ws in lines] != [(a + 4 * k, min(4, n - k)) for k in range(0, n, 4)]:
            return None
        return [x for _, ws in lines for x in ws]
    if len(w) == 3 and w[0] == "crc32":
        a, n = int(w[1], 16), int(w[2], 16)
        m = re.search(r"crc32 for %08x \.\.\. %08x ==> ([0-9a-f]{8})(?=\s)" % (a, a + n - 1), text)
        return m.group(1) if m else None
    raise ValueError(f"{cmd!r} is not a command whose reply may be asked for twice")


def execute(con, exp: dict, out: Path, send_file, known: dict, pl_bytes: int, pl_crc: str, card_name: str, stage: str = "s1a") -> dict:
    """Run the plan on a console object (`cmd(line, timeout) -> (bytes, prompt_seen)`, `interrupt()`), sending files
    with `send_file(con, loady_command, path) -> (bytes, prompt_seen)`. Writes result files into `out`."""
    J = STAGES[stage]["judge"]
    record: dict = {"stage": stage, "steps": [], "problems": [], "replies_not_whole": [], "card_file": card_name, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    problems = record["problems"]
    if "chain" in exp:                               # a starting address given at run time, and where it was taken from
        record["chain"] = exp["chain"]
    if "share" in exp:                               # which share of the census the run is of
        record["share"] = exp["share"]
    if "plan" in exp:                                # S2.3: which run of the step it is
        record["plan"] = exp["plan"]
    if "cor1" in exp:                                # S4: the word a run that writes was given for COR1, and the stored run it was taken from
        record["cor1"] = exp["cor1"]

    def link(call):
        """Everything that goes over the serial line goes through here, and nothing else does. A failure of the line is
        a stop like any other: the steps so far are in the record, the record is written, nothing more is sent."""
        try:
            return call()
        except TRANSPORT as e:
            raise Stop(f"the console failed after {len(record['steps'])} step(s) — {type(e).__name__}: {e}; nothing more was sent") from e

    def note(cmd: str, what: str, text: str, short) -> None:
        """Every reply goes into the record through here — a command's and a file transfer's alike — and is looked at
        before it is taken for anything, and before it may be asked for again."""
        seen = restart_seen(cmd, text)
        record["steps"].append({"n": len(record["steps"]) + 1, "what": what, "cmd": cmd, "reply": text if seen else short(text)})
        if seen:                                      # recorded whole and by name: whether the run is made again is decided
            record["restart"] = {"step": len(record["steps"]), "cmd": cmd, "line": seen}   # by the owner from the record, not here
            raise Stop(f"U-Boot took an exception or the board started again at {cmd!r} (its reply has the line {seen!r}); nothing more was sent")

    def do(cmd: str, what: str, timeout: float = 10) -> str:
        reply, ok = link(lambda: con.cmd(cmd, timeout))
        text = reply.decode("utf-8", "replace")
        note(cmd, what, text, lambda t: t if len(t) < 2000 else t[:300] + " … " + t[-300:])
        if not ok:
            raise Stop(f"no prompt after {cmd!r}")
        return text

    def transfer(loady: str, what: str, path: str) -> tuple[str, bool]:
        reply, ok = link(lambda: send_file(con, loady, path))
        text = reply.decode("utf-8", "replace")
        note(loady, what, text, lambda t: t[-400:])     # a size reported is not enough if the reply also shows a restart
        return text, ok

    def read(cmd: str, what: str, timeout: float = 10):
        """A read-only command whose reply has a known form (nothing else gets past whole()). If the reply is not whole
        the same command is sent again, at most MAX_READS times in all; every reply that was not whole is listed.
        A whole reply is returned as it is, whatever it says. None if no reply was whole. A missing prompt is not
        a reply that is not whole, and neither is one that shows an exception or a restart: there do() stops the run,
        as for any command."""
        for attempt in range(1, MAX_READS + 1):
            got = whole(cmd, do(cmd, what if attempt == 1 else f"{what} (attempt {attempt} of at most {MAX_READS}: the reply before was not whole)", timeout))
            if got is not None:
                return got
            record["replies_not_whole"].append({"cmd": cmd, "what": what, "attempt": attempt})
        return None

    try:
        _, ok = link(con.interrupt)
        if not ok:
            raise Stop("no U-Boot prompt")
        go_text = ""
        for s in before_go(exp, pl_bytes, pl_crc):
            if "ymodem" in s:
                text, ok = transfer(s["cmd"], s["what"], s["ymodem"])
                m = re.search(r"## Total Size\s+= 0x([0-9a-fA-F]+)", text)
                if not ok or not m or int(m.group(1), 16) != s["size"]:
                    raise Stop(f"the transfer for {s['cmd']!r} did not report {s['size']} bytes")
                continue
            if "bit" in s or "crc" in s or "word" in s:   # a status word, a checksum, a word with a known value: asked again if the reply is not whole
                got = read(s["cmd"], s["what"], s.get("timeout", 10))
                if "bit" in s and (got is None or bool(got[0] >> s["bit"][0] & 1) != s["bit"][1]):
                    raise Stop(f"{s['cmd']!r}: {s['check']}" + (f" (read {got[0]:08x})" if got else " (nothing read)"))
                if "word" in s and (got is None or got[0] != s["word"]):
                    raise Stop(f"{s['cmd']!r}: {s['check']}" + (f" (read {got[0]:08x})" if got else " (nothing read)"))
                if "crc" in s and got != s["crc"]:
                    raise Stop(f"{s['cmd']!r}: crc32 {got}, expected {s['crc']}")
                continue
            text = do(s["cmd"], s["what"], s.get("timeout", 10))
            if "card_or_ymodem" in s:
                m = re.search(r"(\d+) bytes read", text)
                record["pl_source"] = "card"
                if not m or int(m.group(1)) != s["size"]:            # not on the card (or not this size): send it
                    record["pl_source"] = "ymodem"
                    text, ok = transfer(f"loady {PL_ADDR:08x}", "the PL design by YMODEM", s["card_or_ymodem"])
                    m = re.search(r"## Total Size\s+= 0x([0-9a-fA-F]+)", text)
                    if not ok or not m or int(m.group(1), 16) != s["size"]:
                        raise Stop(f"the PL design could not be loaded from the card or sent ({s['size']} bytes)")
                continue
            if "expect" in s and not re.search(s["expect"], text):
                raise Stop(f"{s['cmd']!r}: {s['check']}")
            if s.get("go"):
                go_text = text
        record["went"] = True
        m = re.search(r"## Application terminated, rc = 0x([0-9A-Fa-f]+)", go_text)
        record["return_code"] = f"0x{int(m.group(1), 16):x}" if m else None
        record["console"] = [ln.strip() for ln in go_text.splitlines() if re.match(r"SM\d+ ", ln.strip())]   # the prober's lines, of whichever stage ran (stage 10 has two digits)

        # ---- from here on: save first, judge afterwards
        hdr = read(f"md.l {RES_ADDR:08x} 40", "the result header")
        if hdr is None:
            raise Stop(f"the result header could not be read whole in {MAX_READS} attempts")
        (out / "header.bin").write_bytes(b"".join(struct.pack("<I", x) for x in hdr))
        has_header = hdr[0] == 0x31524D53 and hdr[1] == 1
        n, total = hdr[3], hdr[5]
        # How much to save does not depend on the stage that was asked for: a result that is consistent in itself is
        # saved whole and left to the judge. Only if the header fits no layout at all is the size not its own to give;
        # then everything a result could occupy is saved.
        layouts: dict[tuple[int, int], list[str]] = {}       # stages may share a layout (s1b0 and s1b0b do)
        for name, m in STAGES.items():
            layouts.setdefault((m["judge"].HDR, m["judge"].REC), []).append(name)
        having = layouts.get((hdr[7], hdr[6]), [])
        fits = stage if stage in having else having[0] if having else None
        if has_header and fits and n <= STAGES[fits]["judge"].MAX_RECORDS and total == hdr[7] + n * hdr[6]:
            record["result_layout"] = fits
            if fits != stage:
                problems.append(f"the result has the layout of stage {fits}, not of the stage that was run ({stage})")
        else:
            record["result_layout"] = None
            problems.append(("the result header's sizes fit no known layout" if has_header else "there is no result header at the result address (magic or version)")
                            + f" (records {n}, words {total}, record size {hdr[6]}); the largest possible result ({MAX_RESULT_WORDS} words) is saved instead")
            total = MAX_RESULT_WORDS
        nbytes = total * 4
        record["result_words"] = total
        record["board_crc32"] = read(f"crc32 {RES_ADDR:08x} {nbytes:x}", "the result checksum on the board", 20)
        if record["board_crc32"] is None:
            raise Stop("no crc32 of the result from the board")

        text = do(f"fatwrite mmc 0:1 {RES_ADDR:08x} {card_name} {nbytes:x}", "save the result to the card", 60)
        m = re.search(r"(\d+) bytes written", text)
        record["card_written"] = bool(m) and int(m.group(1)) == nbytes
        if not record["card_written"]:
            problems.append(f"the card write was not confirmed for {nbytes} bytes: {text.strip()[-120:]!r}")
        else:                                        # by content, not by U-Boot's word: read the file back and checksum it
            text = do(f"fatload mmc 0:1 {SCRATCH_ADDR:08x} {card_name}", "read the card copy back to a scratch address", 60)   # sent once: it writes memory
            m = re.search(r"(\d+) bytes read", text)
            copy = read(f"crc32 {SCRATCH_ADDR:08x} {nbytes:x}", "the card copy is the result", 20)
            record["card_verified"] = bool(m) and int(m.group(1)) == nbytes and copy == record["board_crc32"]
            if not record["card_verified"]:
                problems.append("the file read back from the card is not the result (size or crc32 differs)")

        # The console is a lossy path (11 of 28 whole-result pulls came back damaged on 2026-11-14, and three attempts at
        # a large result were not always enough). So the result is pulled in pieces: for each the board is asked for its
        # own crc32 of that piece, and the piece is pulled again, a bounded number of times, until the host's copy has
        # it. Every repeat is recorded. In the end the whole must have the crc32 the board gave for the whole result —
        # that, and nothing a piece says, decides whether this is the board's copy.
        record["pull"] = {"piece_words": PIECE_WORDS, "pieces": 0, "repeated": []}
        words: list[int] = []
        for k, at in enumerate(range(0, total, PIECE_WORDS)):
            n_piece = min(PIECE_WORDS, total - at)
            addr = RES_ADDR + 4 * at
            piece = read(f"crc32 {addr:08x} {4 * n_piece:x}", f"the board's checksum of piece {k} of the result", 20)
            if piece is None:
                raise Stop(f"no crc32 of piece {k} of the result from the board")
            for attempt in range(1, MAX_PIECE_PULLS + 1):
                got = md_words(do(f"md.l {addr:08x} {n_piece:x}", f"pull piece {k} of the result over the console (attempt {attempt} of at most {MAX_PIECE_PULLS})", 120))
                crc = f"{zlib.crc32(b''.join(struct.pack('<I', x) for x in got)) & 0xFFFFFFFF:08x}"
                if len(got) == n_piece and crc == piece:
                    break
                record["pull"]["repeated"].append({"piece": k, "attempt": attempt, "words": len(got), "crc32": crc, "board_crc32": piece})
            else:
                raise Stop(f"piece {k} of the result could not be pulled whole in {MAX_PIECE_PULLS} attempts"
                           + ("; the card file holds the result" if record.get("card_verified") else ""))
            words += got
            record["pull"]["pieces"] = k + 1
        raw = b"".join(struct.pack("<I", x) for x in words)
        host_crc = f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"
        record["host_crc32"] = host_crc
        if len(words) != total or host_crc != record["board_crc32"]:        # `total` words were asked for, whichever way it was sized
            (out / "result_unverified.bin").write_bytes(raw)
            raise Stop(f"the pulled copy ({len(words)} words, crc32 {host_crc}) is not the board's ({total} words, crc32 {record['board_crc32']}), "
                       "although each piece matched the board's crc32 of that piece")
        (out / "result.bin").write_bytes(raw)
        # The header was accepted above by its form; here it is held to the copy that has the board's checksum.
        if words[:len(hdr)] != hdr:
            problems.append("the header as it was read before the pull is not the header of the pulled result")

        # The result is the board's and is stored. A judge that ends in an error instead of a verdict — whatever of
        # the host's it was given that it could not read — is said, and the run is recorded as every run is: what
        # follows is still asked of the board, and the record is written. The result can be judged again from its raw
        # words. (Until 2026-11-30 the error ended the run script here, with no record: docs/s3_plan.md, section 22.)
        try:
            verdict = J.judge(words, known, planned_words(exp))
        except Exception as e:                                               # noqa: BLE001 — any error of a judge is this case
            verdict = None
            at = traceback.extract_tb(e.__traceback__)[-1]
            record["judge_error"] = {"error": f"{type(e).__name__}: {e}", "at": f"{Path(at.filename).name}:{at.lineno}, in {at.name}"}
            problems.append(f"the judge ended in an error and gave no verdict ({type(e).__name__}: {e}); the result is stored and no verdict is")
        if verdict is not None:
            (out / "verdict.json").write_text(json.dumps(verdict, indent=1) + "\n")
            record["judge"] = verdict["verdict"]
            if record["return_code"] != verdict.get("expected_return_code"):
                problems.append(f"the return code was {record['return_code']}, the result implies {verdict.get('expected_return_code')}")
            if record["console"] != verdict.get("expected_console"):
                problems.append(f"the console showed {record['console']}, the result implies {verdict.get('expected_console')}")
        live = read("md.l f800700c 1", "status afterwards")
        record["int_sts_afterwards"] = f"{live[0]:08x}" if live else None
        if not live or not live[0] & J.PCFG_DONE or live[0] & J.ERR_MASK:
            problems.append(f"the live status after the run is {record['int_sts_afterwards']}: PCFG_DONE clear or an error bit set")
        after = read(f"crc32 {IMG_ADDR:08x} {exp['image_bytes']:x}", "the prober image in RAM after the run")
        if after != exp["image_crc32"]:
            problems.append(f"the prober image in RAM after the run has crc32 {after}, not {exp['image_crc32']}: what ran may not be what was checked")
        do("version", "U-Boot still answers")
    except Stop as e:
        record["stop"] = str(e)
        problems.append(str(e))
    record["verdict"] = "PASS" if record.get("judge") == "PASS" and not problems else "FAIL"
    (out / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    return record


def ymodem_send(con, loady: str, path: str):
    """Send one file with `sb` over the console's serial port."""
    import serial
    from uboot_console import DEV
    con.s.reset_input_buffer(); con.tx(loady.encode() + b"\r")
    end = time.time() + 8; got = b""
    while time.time() < end and b"## Ready for binary (ymodem) download" not in got:
        d = con.s.read(4096); got += d; con.log.write(d)
    if b"## Ready for binary" not in got:
        return got, False
    time.sleep(0.5); con.s.close()
    with open(DEV, "rb+", buffering=0) as port:
        r = subprocess.run(["sb", "-k", path], stdin=port, stdout=port, stderr=subprocess.PIPE, timeout=900)
    con.s = serial.Serial(DEV, 115200, timeout=0.1)
    reply, ok = con.until_prompt(20)
    return reply, ok and r.returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--go", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--stage", choices=sorted(STAGES), default="s1a")
    ap.add_argument("--start", type=lambda s: int(s, 16), help="hex; only for a set whose starting address is given at run time (s1b2, s1b3, s1b4, s1b5)")
    ap.add_argument("--start-from", default="given on the command line", help="where the starting address was taken from; recorded, not used")
    ap.add_argument("--share", type=int, help="which share of the census's addresses (s2_2, s2_4f, s2_5f, s3_2, s3_4f), which run of the singles (s2_3s, s2_4s, s2_5s), or which share of part 1's reads (s3_4w); only for those sets")
    a = ap.parse_args()
    if STAGES[a.stage].get("taken"):                 # BRAM.18: nothing is sent, and nothing is said of what would be
        print(f"REFUSED: no run of {a.stage} is made: its runs were made as an experiment on 2026-12-27 and are taken by host/bramr_chain.py "
              "(docs/bram_plan.md, section 60.4)"); return 2
    exp = json.loads(STAGES[a.stage]["expected"].read_text())
    if "s4_0" in STAGES[a.stage]:                    # S4.1: the word for COR1 is what S4.0 read, and there is no run before that is stored
        try:
            exp = with_cor1(a.stage, exp)
        except ValueError as e:
            print(f"REFUSED: {e}"); return 2
    if a.stage in PLANS_AT_RUN_TIME:
        try:
            exp = with_plan(a.stage, exp, a.share)
        except ValueError as e:
            print(f"REFUSED: {e}"); return 2
    elif (a.share is not None) != (a.stage in SHARES_AT_RUN_TIME):
        print(f"REFUSED: {a.stage} is run a share at a time (--share)" if a.share is None else f"REFUSED: {a.stage} has no shares"); return 2
    elif a.share is not None:
        try:
            exp = with_share(a.stage, exp, a.share)
        except ValueError as e:
            print(f"REFUSED: {e}"); return 2
    if a.start is not None:
        try:
            exp = with_start(a.stage, exp, a.start, a.start_from)
        except ValueError as e:
            print(f"REFUSED: {e}"); return 2
    if not pl_file(exp).is_file():
        print(f"REFUSED: the PL design of this set is not staged ({pl_file(exp)})"); return 2
    img, pl = IMAGE.read_bytes(), pl_file(exp).read_bytes()
    if hashlib.sha256(img).hexdigest() != exp["image_sha256"]:
        print("REFUSED: the image on disk is not the one the tests fixed in expected.json"); return 2
    if hashlib.sha256(pl).hexdigest() != exp["pl_design"]["sha256"] or len(pl) != exp["pl_design"]["bytes"]:
        print("REFUSED: the staged PL design is not the one this set was fixed with"); return 2
    pl_crc = f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}"
    if a.out and (a.out.exists() or a.out.is_symlink()):   # asked before the dry run as well: a dry run with --out says what the run itself would say of it
        print("REFUSED: --out must name a directory that does not exist yet"); return 2
    if a.dry_run or not a.go:
        print(f"stage {a.stage}" + (f", starting at {exp['chain']['start']} ({exp['chain']['from']})" if "chain" in exp else "")
              + (f", share {exp['share']['index']} of {exp['share']['of']}: {exp['share']['reads']} reads, {exp['share']['frames']} frames, "
                 f"{exp['share']['first']} .. {exp['share']['last']}" if "share" in exp else "")
              + (f", {ONE_RUN[exp['plan']['kind']].split(' is ')[0] if exp['plan']['kind'] in ONE_RUN else ('part 1, share %d' if exp['plan']['kind'] == 'find' else 'part 2, share %d' if exp['plan']['kind'] == s3_4_states.WHICH else 'the member whole, share %d' if exp['plan']['kind'] == s5_states.WHOLE else 'the singles, run %d') % exp['plan']['share']}: {exp['plan']['states']} states, "
                 f"{exp['plan']['entries']} entries in the list of accesses, {exp['plan']['reads']} reads a state, {exp['plan']['first']} .. {exp['plan']['last']}"
                 if "plan" in exp else "")
              + (f", the word for COR1 {exp['cor1']['word']} ({exp['cor1']['from']})" if "cor1" in exp else ""))
        print(f"image {exp['image_sha256']}  ({exp['image_bytes']} bytes)")
        print(f"PL    {exp['pl_design']['sha256']}  ({len(pl)} bytes)\n")
        steps = before_go(exp, len(pl), pl_crc)
        for i, s in enumerate(steps, 1):
            print(f"{i:3d}. {s['cmd']:44s} # {s['what']}  ->  {s['check']}")
            if "card_or_ymodem" in s:                 # the branch taken when the card has no file of that size
                branch = f"loady {PL_ADDR:08x}"
                print(f"{i:3d}a. {branch:43s} # ONLY IF step {i} did not report {s['size']} bytes read: send the PL design by YMODEM  ->  U-Boot reports the same size")
        print("     --- after go, whatever it reported: save first, judge afterwards ---")
        size = f"{STAGES[a.stage]['judge'].HDR}+{STAGES[a.stage]['judge'].REC}*N"   # the header — with the PL block, where the stage has one — and N records
        for i, (cmd, what, check) in enumerate(AFTER_GO, len(steps) + 1):
            cmd = cmd.replace("64+266*N", size)
            print(f"{i:3d}. {cmd:44s} # {what}  ->  {check}")
        print("     branches after go:")
        print(f"       - if the header fits no known layout, or there is no header: <bytes> is 4*{MAX_RESULT_WORDS}, the largest result any stage can produce")
        print("       - the card read-back (fatload and its crc32) is done only if fatwrite confirmed the size; otherwise the run fails, and the pull still happens")
        print(f"       - a piece that does not have the board's crc32 of it is pulled again, at most {MAX_PIECE_PULLS} times in all, every repeat recorded; if a piece cannot be had, or the whole does not have the board's crc32, the run stops there")
        print(f"     a reply that is not whole (before go or after it): only `md.l` of a few words and `crc32` are sent again, at most {MAX_READS} times in all,")
        print("       every attempt recorded; a whole reply with another value than the one wanted stops or fails the run as before; nothing else is ever sent twice")
        print("\nDry run: nothing was sent.")
        return 0
    if not a.out:
        print("REFUSED: --out must name a directory that does not exist yet"); return 2
    a.out.mkdir(parents=True)
    if "list" in exp:                                # the list as it is sent, kept beside the run's record
        (a.out / "list.bin").write_bytes(list_bytes(exp))
        exp = dict(exp, list_file=str(a.out / "list.bin"))
    if "acc" in exp:                                 # and the list of accesses
        (a.out / "acc.bin").write_bytes(acc_bytes(exp))
        exp = dict(exp, acc_file=str(a.out / "acc.bin"))
    if exp.get("wblk"):                              # and the write block of a run that writes
        (a.out / "wblk.bin").write_bytes(wblk_bytes(exp))
        exp = dict(exp, wblk_file=str(a.out / "wblk.bin"))
    os.environ["SELFMAP_CONSOLE_LOG"] = str(a.out / "console.log")
    from uboot_console import UB
    card_name = "s%07x.bin" % (int(time.time()) & 0xFFFFFFF)
    record = execute(UB(), exp, a.out, ymodem_send, known_for(a.stage), len(pl), pl_crc, card_name, a.stage)
    print("stop:", record.get("stop")); print("problems:", record["problems"]); print("verdict:", record["verdict"])
    return 0 if record["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
