"""Stage 10 (S4) on the host twin — docs/s4_plan.md, sections 6, 7 and 14.

Stage 9 with one mark more: at a MARK_WRITE the prober reads two frames twice, sends the first back — with one bit
flipped where the run's block allows it, or with none — and the second as it was, reads both again, and reads STAT.
The device and what a write does to it are models here (prober/twin_hal.c: every frame of a write but the last is
written; a bit that is a place of the RAM sets the cell). These tests are about the prober: the one stream it can
send, what its two guards refuse, what it refuses before anything is touched, in which order it asks, what it writes
down, and where it stops — and that after a stop nothing more is written."""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import packets  # noqa: E402
import scratch_dirs  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
from test_prober_s1b0 import FRAMES, TWIN  # noqa: E402
from test_prober_s2_2 import HI, ID_WORD, LO, PL, REF, SLCR_WORDS, successors  # noqa: E402
from test_prober_s2_3 import COLUMN, COLUMN_READS, DESIGN, once, ram_map  # noqa: E402

# The image, pinned here and nowhere else by its hash. Since BRAM.15 (docs/bram_plan.md, section 51) it is the image
# after S4's two: the write block may be of a third form, a barrier stands before and after every transfer, and every
# stage has the gates of the L2 cache and of SEU_EN. The two of S4 are kept with every stored run made with them, and
# what they were is held where those are (tests/test_board_evidence.py): the first ran S4.0 to round 1 of S4.4e, the
# second every step from round 2 of S4.4e to BRAM.13.
IMAGE_SHA256 = "a895b78a39b2e123e30bfdcc93d274bf8083f897f30f7eccacd4eb7fe6550fd1"
IMAGE_BYTES = 25380
IMAGE_OF_S4_0 = ("413c28e303dc13cd244204e31dc4683b87db008c2250937009d831d521146189", 23392)
IMAGE_OF_S4_4E = ("0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3", 23940)
BUILD = ROOT / "build" / "prober"
REC, FARBLK, DATA, FRAME, FIXED = 480, 68, 76, 101, 16
NONE = 15                                              # a read that reads no frame
KIND_WRITE = 4
OP_REG, OP_WREAD = 0x200, 0x400
REG_IDCODE, REG_CTL0, REG_STAT, REG_COR0, REG_COR1 = 1, 2, 3, 4, 5
IDCODE, ID_SENT, CTL0, COR1 = 0x13722093, 0x03722093, 0x00000501, 0xF0000000    # the twin's words; what a write carries of the first
WR_BUF, WBLK_ADDR = 0x10400000, 0x101E0000
S_DONE, S_BAD_PARAMS, S_STOP_INTERFACE, S_STOP_PL, S_STOP_WRITE = 0x001, 0x500, 0x200, 0xA00, 0xB00
C_DEVERR, C_TIMEOUT, C_DONE_DROPPED = 0x21, 0x22, 0x23
C_W_UNSTABLE, C_W_REFUSED, C_W_NOT_AS_SENT, C_W_STAT, C_W_GATE, C_W_MARK = 0x40, 0x41, 0x42, 0x43, 0x44, 0x45
SEU_ERR = 0x20
# The made-up device of the stage-9 tests: the RAM's 256 cells lie in three frames of a column of seven. A write goes
# to the first of the three, and the frame after it is one of them too — as on the board (docs/s4_plan.md, section 4).
F = 0xA03
WORDS = 231
# The one stream a write may be (docs/s4_plan.md, section 6), written here and not taken from the prober: the words
# before the two frames, with the IDCODE word and the address left open, and the words after them.
HEAD = [0xFFFFFFFF] * 8 + [0xAA995566, 0x20000000, 0x30008001, 0x00000007, 0x20000000, 0x20000000, 0x30018001, None,
                           0x30008001, 0x00000001, 0x20000000, 0x30002001, None, 0x30004000, 0x500000CA]
TAIL = [0x30008001, 0x0000000D, 0x20000000, 0x20000000, 0x20000000, 0x20000000]
AT_ID, AT_FAR, AT_DATA, AT_TAIL = 15, 20, 23, 225


def head(far: int, idw: int = ID_SENT) -> list[int]:
    return [idw if i == AT_ID else far if i == AT_FAR else w for i, w in enumerate(HEAD)]


def stream(far: int, data: list[int], idw: int = ID_SENT) -> list[int]:
    return head(far, idw) + list(data) + TAIL


def twin(*args: str) -> str:
    subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
    return subprocess.run([str(TWIN), *args], check=True, capture_output=True, text=True, timeout=60).stdout


def guard_write(words: list[int], far: int = F, idw: int = ID_SENT) -> int:
    return int(twin("guardwrite", f"{idw:x}", f"{far:x}", *[f"{w:x}" for w in words]), 16)


def params(n_list: int, n_states: int, n_acc: int, may_write: int, writes: int, **over) -> list[int]:
    w = [0] * 32
    w[0:10] = [0x31504D53, 1, 10, LO, HI, REF, 0, n_states, 0, 1000]
    w[15] = 2 << 8                                     # the wait that touches no memory
    w[16] = n_list
    w[18], w[19] = n_acc, may_write
    w[20], w[21], w[22], w[23] = writes, ID_SENT, CTL0, COR1
    w[24], w[25], w[26] = PL, PL + 0x1F, ID_WORD
    w[28:32] = SLCR_WORDS
    for k, v in over.items():
        w[int(k[1:])] = v                              # w7=..., w20=...: a word of the block by its number
    return w


def block(fars=(F,), places=(), entries=((F, st.FLIP_NONE),)) -> list[int]:
    return st.write_block(list(fars), list(places), list(entries))


READS = COLUMN_READS                                   # (0xa00, 3), (0xa03, 3), (0xa06, 1)


class Run:
    """One run of stage 10 on the twin. `kind`: which of the lists of S4.0, S4.1 and S4.2; or `entries` given."""

    def __init__(self, kind: str = st.LOADED, fault: str = "", entries=None, wblk=None, cells=None, creg: str = "", reads=None,
                 n_states=None, srl_cells=None, device=None, frames=None, bit5: bool = False, quiet4=None, shifts: bool = False, srlw: str = "",
                 **over) -> None:
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smtwin10_"))
        self.reads = READS if reads is None else reads
        self.cells = ram_map() if cells is None else cells
        cell = None
        if kind in st.FLIPS and entries is None:        # S4.2: the cell by the step's rule, from the map of the device the run is made on
            cell = st.the_cell(kind, {"entries": [{"address": f"{far:#010x}/{word}/{bit}", "cell": st9.DEPTH * k + a, "inverted": bool(inv)}
                                                  for a, k, far, word, bit, inv in self.cells]}, F)
        self.entries = st.accesses(kind, DESIGN, cell) if entries is None else entries
        self.writes = st.n_writes(self.entries)
        own = block() if cell is None else block(places=((F, cell["word"], 1 << cell["bit"]),), entries=((F, cell["word"] << 8 | cell["bit"]),) * 2)
        self.wblk = (own if self.writes else []) if wblk is None else wblk
        self.list = s2_2_shares.list_words(self.reads)
        self.acc = st9.acc_words(self.entries, DESIGN)
        self.n_states = sum(1 for k, a, v in self.entries if k == st.A_MARK and v == st.MARK_END) if n_states is None else n_states
        self.params = params(len(self.list), self.n_states, len(self.entries), st9.may_write(self.entries, DESIGN), self.writes, **over)
        held = {**FRAMES, **(frames or {})}             # `frames`: what other frames of the made-up device hold, {address: 101 words}
        (tmp / "frames.txt").write_text("\n".join(" ".join(f"{x:x}" for x in [far] + words) for far, words in held.items()) + "\n")
        (tmp / "params.txt").write_text("\n".join(f"{x:x}" for x in self.params) + "\n")
        (tmp / "list.txt").write_text("\n".join(f"{x:x}" for x in self.list) + "\n")
        (tmp / "acc.txt").write_text("\n".join(f"{x:x}" for x in self.acc) + "\n")
        (tmp / "wblk.txt").write_text("\n".join(f"{x:x}" for x in self.wblk) + "\n")
        (tmp / "rammap.txt").write_text("".join("%d %d %x %d %d %d\n" % c for c in self.cells))
        env = dict(os.environ)
        for name in ("SM_FAULT", "SM_CREG", "SM_SHIFTS", "SM_SRLMAP", "SM_DESIGN", "SM_BINIT", "SM_BMAP", "SM_FFMAP", "SM_DMAP", "SM_BIT5", "SM_QUIET4", "SM_SRLW"):
            env.pop(name, None)
        env["SM_DIRTY"] = "1"                           # memory that holds something, as on a board
        env["SM_FAR_RULE"] = "skip"
        env["SM_SUCC"], env["SM_SHOWS"] = successors()
        if device is not None:                          # another device than the made-up one: which address follows which, what the register shows
            env["SM_SUCC"] = ",".join(f"{a:x}:{b:x}" for a, b in device["succ"].items())
            env["SM_SHOWS"] = ",".join(f"{a:x}:{b:x}" for a, b in device["shows"].items())
        env["SM_LIST"], env["SM_ACC"], env["SM_RAMMAP"], env["SM_WBLK"] = (str(tmp / n) for n in ("list.txt", "acc.txt", "rammap.txt", "wblk.txt"))
        if fault:
            env["SM_FAULT"] = fault
        if creg:
            env["SM_CREG"] = creg
        if bit5:                                        # S4.3: bit 5 of the status as the board showed it in S2.2 and S4.2 (prober/twin_hal.c)
            env["SM_BIT5"] = "rule"
        if srl_cells is not None:                       # where outputs of the shift registers show, in the form of the RAM's places
            (tmp / "srlmap.txt").write_text("".join("%d %d %x %d %d %d\n" % c for c in srl_cells))
            env["SM_SRLMAP"] = str(tmp / "srlmap.txt")
        if quiet4 is not None:                          # S4.4b: the sets of four places said quiet, each ((word, bit), ...) (prober/twin_hal.c)
            (tmp / "quiet4.txt").write_text("".join(" ".join(f"{w} {b}" for w, b in four) + "\n" for four in quiet4))
            env["SM_QUIET4"] = str(tmp / "quiet4.txt")
        if shifts:                                      # S4.4c: a run that shifts the registers through the design, and means it
            env["SM_SHIFTS"] = "allowed"
        if srlw:                                        # S4.4c: what a write to a place of a shift register's output does (prober/twin_hal.c)
            env["SM_SRLW"] = srlw
        done = subprocess.run([str(TWIN), "run", str(tmp / "frames.txt"), str(tmp / "params.txt"), str(tmp / "result.bin")],
                              capture_output=True, text=True, env=env, timeout=120)
        if done.returncode:
            raise AssertionError(f"the twin ended with {done.returncode}: {done.stderr[-300:]}")
        self.lines = [line.split() for line in done.stdout.splitlines()]
        raw = (tmp / "result.bin").read_bytes()
        self.words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        self.rc = int([e for e in self.lines if e[0] == "RC"][0][1], 16)
        self.uart = bytes(int(x, 16) for x in [e for e in self.lines if e[0] == "UART"][0][1:]).decode()
        self.violations = [" ".join(e) for e in self.lines if e[0] == "VIOLATION"]
        self.accesses = [(e[0], int(e[1], 16), int(e[2], 16)) for e in self.lines if e[0] in ("R", "W")]
        self.dmas = [e for e in self.lines if e[0] == "DMA"]
        self.written = [(int(e[2][4:], 16), int(e[3][6:])) for e in self.lines if e[0] == "WRITE"]   # (address, words) of every write the engine saw
        h = self.words
        self.status, self.n_records, self.n_anomalies, self.total, self.hdr_words, self.stop_record = h[2], h[3], h[4], h[5], h[7], h[18]
        self.n_log = len(st9.planned_log(self.entries, DESIGN))
        self.hb = 64 + FIXED + 2 * self.n_log
        self.plb = self.words[64:self.hb] if len(self.words) >= self.hb else self.words[64:]

    def raw(self, i: int) -> list[int]:
        return self.words[self.hb + i * REC: self.hb + (i + 1) * REC]

    def rec(self, i: int) -> dict:
        r = self.raw(i)
        return {"far": r[0], "kind": r[1], "code": r[2], "sts": r[3], "polls": r[4], "n": r[14], "op": r[15], "state": r[12], "guard": r[13],
                "cleared": r[10], "value": r[FARBLK + 4], "after": r[FARBLK + 7], "stream": r[DATA:DATA + WORDS],
                "frames": [r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)] for j in range(min(r[14], REC // FRAME) if r[14] != NONE and r[1] != KIND_WRITE else 0)]}   # never more than a record holds: a result whose records are not where they are looked for gives any word here

    def recs(self) -> list[dict]:
        return [self.rec(i) for i in range(min(self.n_records, max(0, len(self.words) - self.hb) // REC))]   # and never more records than the result has words for

    def pl_log(self) -> list[tuple[int, bool, int]]:
        n = min(self.plb[1], (len(self.plb) - FIXED) // 2)
        return [(self.plb[FIXED + 2 * i] & ~3, bool(self.plb[FIXED + 2 * i] & 1), self.plb[FIXED + 1 + 2 * i]) for i in range(n)]

    def touched(self) -> bool:
        return bool(self.accesses or self.dmas)

    def write_at(self) -> int:
        """Which record is the write's (the first, if several)."""
        return [i for i in range(self.n_records) if self.rec(i)["kind"] == KIND_WRITE][0]

    def order(self) -> list[str]:
        """What was done, in order: 'pl' an access to the design, 'dma' a transfer, 'WRITE' the engine taking frames."""
        out = []
        for e in self.lines:
            if e[0] in ("R", "W") and PL <= int(e[1], 16) < PL + 0x1000:
                out.append("pl")
            elif e[0] in ("DMA", "WRITE"):
                out.append("dma" if e[0] == "DMA" else "WRITE")
        return out


class TheImage(unittest.TestCase):
    def test_the_image_is_the_one_of_bram_15(self):
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "all"], check=True)
        image = (BUILD / "prober.bin").read_bytes()
        import hashlib
        self.assertEqual((hashlib.sha256(image).hexdigest(), len(image)), (IMAGE_SHA256, IMAGE_BYTES))


class UnderTheSanitizers(unittest.TestCase):
    def test_the_runs_of_stage_10_touch_no_memory_that_is_not_theirs(self):
        """2026-12-05: the buffer of a write lay one word past the memory the twin had, and every test passed — the
        words went into whatever the compiler had put after it. The twin built with the address and undefined-behaviour
        sanitizers, through a run of each kind and the ways a write ends: it must end as the plain twin does (the
        harness fails a twin that ends with a code, which is how a sanitizer speaks)."""
        global TWIN
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin_asan"], check=True)
        saved = (TWIN, os.environ.get("ASAN_OPTIONS"), os.environ.get("UBSAN_OPTIONS"))

        def seen(r: Run):
            return r.status, r.n_records, r.violations, r.written, [x["code"] for x in r.recs()], r.pl_log()

        try:
            plain = {(kind, fault): seen(Run(kind, fault=fault)) for kind in st.KINDS for fault in ("", "wother@1", "wbuf@30", "wtimeout@1", "wpad@1", "wdeaf@1")}
            # and the block changed after it was held to its form: a flip whose bit is none is no shift the language defines (review, section 17)
            plain.update({(st.LOADED, fault): seen(Run(st.LOADED, fault=fault)) for fault in ("blkbit", "blkflip", "blkfar")})
            TWIN = ROOT / "build" / "prober" / "twin_asan"
            os.environ["ASAN_OPTIONS"] = "detect_stack_use_after_return=1:abort_on_error=0:exitcode=99"
            os.environ["UBSAN_OPTIONS"] = "halt_on_error=1:exitcode=98"
            for (kind, fault), what in plain.items():
                with self.subTest(kind=kind, fault=fault):
                    self.assertEqual(seen(Run(kind, fault=fault)), what)
        finally:
            TWIN = saved[0]
            for name, value in (("ASAN_OPTIONS", saved[1]), ("UBSAN_OPTIONS", saved[2])):
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value

    def test_the_sanitizer_twin_is_the_one_that_is_run(self):
        """That the test above runs what it says: a twin put in the place of the twin is the one the harness starts."""
        global TWIN
        saved = TWIN
        try:
            TWIN = Path("/nonexistent/twin")
            with self.assertRaises((FileNotFoundError, AssertionError)):
                Run(st.NONE)
        finally:
            TWIN = saved


class TheStream(unittest.TestCase):
    """The words of a write, the write guard, and the host's reading of them."""

    def test_the_generator_makes_the_words_of_the_plan(self):
        out = twin("genwrite", f"{ID_SENT:x}", f"{F:x}").splitlines()
        self.assertEqual([int(w, 16) for w in out[0].split()], head(F))
        self.assertEqual([int(w, 16) for w in out[1].split()], TAIL)
        self.assertEqual(len(head(F)) + 2 * FRAME + len(TAIL), WORDS)

    def test_the_guard_takes_the_stream_whatever_the_frames_hold(self):
        for data in ([0] * 202, [0xFFFFFFFF] * 202, [0x30008001, 0x0000000A] * 101, list(range(202))):
            self.assertEqual(guard_write(stream(F, data)), 0)

    def test_the_guard_refuses_every_other_word_at_every_place_that_is_not_data(self):
        good = stream(F, [0x5A5A5A5A] * 202)
        for i in list(range(AT_DATA)) + list(range(AT_TAIL, WORDS)):
            for other in (0x20000000, 0x30008001, 0x0000000A, 0x00000005, 0xAA995566, 0xFFFFFFFF, good[i] ^ 1):
                if other == good[i]:
                    continue
                bad = list(good); bad[i] = other
                self.assertNotEqual(guard_write(bad), 0, f"word {i} as {other:#010x}")

    def test_the_guard_refuses_another_length_another_address_another_idcode(self):
        good = stream(F, [0] * 202)
        self.assertNotEqual(guard_write(good[:-1]), 0)
        self.assertNotEqual(guard_write(good + [0x20000000]), 0)
        self.assertNotEqual(guard_write(good, far=F + 1), 0, "the address in the stream is not the address meant")
        self.assertNotEqual(guard_write(good, idw=ID_SENT ^ 1), 0)
        self.assertNotEqual(guard_write(stream(F, [0] * 202, IDCODE), idw=IDCODE), 0, "an IDCODE word with its four highest bits")
        self.assertNotEqual(guard_write(stream(F, [0] * 101)), 0, "one frame")
        self.assertNotEqual(guard_write(stream(F, [0] * 303)), 0, "three frames")

    def test_the_host_reads_the_stream_as_the_one_write_and_agrees_with_the_guard(self):
        good = stream(F, [0x12345678] * 202)
        self.assertEqual(packets.write_problems(good, {F}, ID_SENT), [])
        for i in list(range(AT_DATA)) + list(range(AT_TAIL, WORDS)):
            for other in (0x20000000, 0x30008001, 0x0000000A, 0xFFFFFFFF, good[i] ^ 1):
                if other == good[i]:
                    continue
                bad = list(good); bad[i] = other
                self.assertTrue(packets.write_problems(bad, {F}, ID_SENT), f"word {i} as {other:#010x}: the host takes it")
                self.assertNotEqual(guard_write(bad), 0, f"word {i} as {other:#010x}: the guard takes it")
        self.assertTrue(packets.write_problems(good, {F + 1}, ID_SENT), "an address the run may not write")
        self.assertTrue(packets.write_problems(good, {F}, ID_SENT ^ 2))
        self.assertTrue(packets.write_problems(good[:-1], {F}, ID_SENT))
        self.assertTrue(packets.write_problems(good + [0x20000000], {F}, ID_SENT), "a word more than the stream has")
        self.assertTrue(packets.write_problems(good[1:], {F}, ID_SENT), "seven dummy words")
        self.assertTrue(packets.write_problems([0xFFFFFFFF] + good, {F}, ID_SENT), "nine dummy words")
        self.assertTrue(packets.write_problems(stream(F, [0] * 202, IDCODE), {F}, IDCODE), "an IDCODE word with its four highest bits, although the stream has that word")
        for frames in (1, 3):                           # a stream whole in itself, of another count of frames
            other = stream(F, [0] * 101 * frames); other[AT_DATA - 1] = 0x50000000 | 101 * frames
            self.assertTrue(packets.write_problems(other, {F}, ID_SENT), f"{frames} frame(s)")
            self.assertNotEqual(guard_write(other), 0, f"{frames} frame(s)")

    def test_what_is_never_sent_is_refused_by_both_wherever_it_is_put(self):
        """GRESTORE, START, DGHIGH/LFRM, AGHIGH, SHUTDOWN, IPROG, MFW, GCAPTURE, RCAP; a write of MASK, CTL0, CTL1, COR0, COR1,
        MFWR, CBC, the CRC register (docs/s4_plan.md, section 6): in place of the three commands, and of the headers."""
        good = stream(F, [0] * 202)
        for at in (11, 17, AT_TAIL + 1):               # where RCRC, WCFG and DESYNC stand
            for cmd in (10, 5, 3, 8, 11, 15, 2, 12, 6, 4, 0):
                if cmd == good[at]:
                    continue
                bad = list(good); bad[at] = cmd
                self.assertNotEqual(guard_write(bad), 0, f"CMD {cmd} at {at}")
                self.assertTrue(packets.write_problems(bad, {F}, ID_SENT), f"CMD {cmd} at {at}")
        for at in (10, 14, 16, 19, 21, AT_TAIL):       # where a header of one word stands
            for reg in (6, 5, 24, 9, 14, 10, 11, 0, 8, 13, 16, 17, 22, 31):
                bad = list(good); bad[at] = 0x30000001 | reg << 13
                self.assertNotEqual(guard_write(bad), 0, f"a write of register {reg} at {at}")
                self.assertTrue(packets.write_problems(bad, {F}, ID_SENT), f"a write of register {reg} at {at}")

    def test_no_read_only_check_takes_a_write(self):
        good = stream(F, [0] * 202)
        self.assertNotEqual(int(twin("guard", f"{LO:x}", f"{HI:x}", "194", *[f"{w:x}" for w in good]), 16), 0)
        self.assertTrue(packets.readonly_problems(good, LO, HI, 404))

    def test_cor1_is_the_sixth_register_a_stage_may_read(self):
        self.assertEqual(twin("genreg", "5").split(), ["20000000", "2801c001", "20000000", "20000000"])
        cor1, mask = ([0x20000000, h, 0x20000000, 0x20000000] for h in (0x2801C001, 0x2800C001))
        self.assertEqual(int(twin("guard", f"{LO:x}", f"{HI:x}", "194", *[f"{w:x}" for w in cor1]), 16), 0)
        self.assertEqual(packets.readonly_problems(cor1, LO, HI, 404), [])
        self.assertNotEqual(int(twin("guard", f"{LO:x}", f"{HI:x}", "194", *[f"{w:x}" for w in mask]), 16), 0)
        self.assertTrue(packets.readonly_problems(mask, LO, HI, 404))
        self.assertEqual(twin("genreg", "6").split()[1], "28002001", "a seventh choice is the FAR register, as an unknown choice always was")


def regs(r: Run, first: int) -> list[tuple[int, int, int]]:
    """(op, frames, value) of the five records from `first` on."""
    return [(r.rec(first + k)["op"], r.rec(first + k)["n"], r.rec(first + k)["value"]) for k in range(5)]


FIVE = [(OP_REG | REG_IDCODE, NONE, IDCODE), (OP_REG | REG_CTL0, NONE, CTL0), (OP_REG | REG_STAT, NONE, 0x401079FC),
        (OP_REG | REG_COR0, NONE, 0xF2003FE5), (OP_REG | REG_COR1, NONE, COR1)]


class NoWrite(unittest.TestCase):
    """S4.0's run: stage 10 with a list that has no write."""

    def run10(self) -> Run:
        return once("s4 none", lambda: Run(st.NONE))

    def run9(self):
        from test_prober_s2_3 import Run as Run9
        return once("s4 none as stage 9", lambda: Run9(states=st9.code_run()[:1]))

    def test_it_ends_done_with_the_records_the_plan_counts_and_nothing_amiss(self):
        r = self.run10()
        self.assertEqual((r.status, r.rc, r.violations), (S_DONE, 0, []))
        self.assertEqual(r.n_records, 2 + 10 + len(READS))
        self.assertEqual(r.total, st.result_words(1, len(READS), r.n_log, 0))
        self.assertEqual(r.uart.splitlines()[0], "SM10 start")
        self.assertIn(f"SM10 end status=00000001 records={r.n_records:08x}", r.uart)
        self.assertEqual(r.written, [], "no frame reached the engine")
        self.assertFalse([e for e in r.lines if e[0] == "STREAM" and "30004000" in e], "no FDRI header was sent")

    def test_the_five_registers_are_read_before_the_state_and_after_it_in_their_order(self):
        r = self.run10()
        self.assertEqual(regs(r, 1), FIVE)
        self.assertEqual(regs(r, 6 + len(READS)), FIVE)
        self.assertEqual([r.rec(i)["code"] for i in range(r.n_records)], [0] * r.n_records)

    def test_it_makes_the_accesses_and_reads_the_frames_stage_9_makes_with_the_same_lists(self):
        ten, nine = self.run10(), self.run9()
        self.assertEqual(ten.entries, nine.entries, "the list is S2.3's first state, entry for entry")
        self.assertEqual(ten.pl_log(), nine.pl_log())
        self.assertEqual([ten.rec(6 + k)["frames"] for k in range(len(READS))], [nine.rec(2 + k)["frames"] for k in range(len(READS))])
        self.assertEqual([(ten.rec(6 + k)["far"], ten.rec(6 + k)["n"], ten.rec(6 + k)["op"]) for k in range(len(READS))],
                         [(nine.rec(2 + k)["far"], nine.rec(2 + k)["n"], nine.rec(2 + k)["op"]) for k in range(len(READS))])

    def test_no_gate_of_a_write_is_held_in_a_run_with_none(self):
        """S4.0 reads a COR1 nobody has seen: the words the block of parameters names for IDCODE, CTL0 and COR1 are held
        when a write is met, and a run with no write meets none."""
        r = Run(st.NONE, creg="cor1:12345678,ctl0:00000401,idcode:23722093")
        self.assertEqual((r.status, r.violations), (S_DONE, []))
        self.assertEqual(r.rec(5)["value"], 0x12345678)

    def test_a_run_with_no_write_looks_at_no_block(self):
        r = Run(st.NONE, wblk=[0xDEADBEEF] * 40)
        self.assertEqual((r.status, r.violations), (S_DONE, []))
        self.assertFalse([a for k, a, v in r.accesses if WBLK_ADDR <= a < WBLK_ADDR + 0x1000])


class OneWrite(unittest.TestCase):
    """S4.1's runs: one write, no bit changed."""

    def loaded(self) -> Run:
        return once("s4 loaded", lambda: Run(st.LOADED))

    def set(self) -> Run:
        return once("s4 set", lambda: Run(st.SET))

    def test_both_runs_end_done_with_one_write_and_nothing_amiss(self):
        for r in (self.loaded(), self.set()):
            self.assertEqual((r.status, r.rc, r.violations), (S_DONE, 0, []))
            self.assertEqual(r.n_records, 2 + 10 + 3 * len(READS) + 5)
            self.assertEqual(r.total, st.result_words(3, len(READS), r.n_log, 1))
            self.assertEqual(r.written, [(F, 202)], "one write, at the address of the block, of two frames")
            self.assertEqual([x["code"] for x in r.recs()], [0] * r.n_records)
            self.assertEqual(r.pl_log(), [(a, w, v) for a, w, v in r.pl_log()])
            self.assertEqual(len(r.pl_log()), r.n_log)

    def test_the_five_records_of_the_write(self):
        for r in (self.loaded(), self.set()):
            w = r.write_at()
            a, b, wr, c, stat = (r.rec(i) for i in range(w - 2, w + 3))
            self.assertEqual([(x["far"], x["n"], x["op"], x["state"]) for x in (a, b, c)], [(F, 2, OP_WREAD + k, 1) for k in range(3)])
            self.assertEqual(a["frames"], b["frames"])
            self.assertEqual((wr["far"], wr["kind"], wr["n"], wr["op"], wr["state"], wr["guard"], wr["value"]), (F, KIND_WRITE, 2, 0, 1, 0, st.FLIP_NONE))
            self.assertEqual(wr["stream"], stream(F, b["frames"][0] + b["frames"][1]), "the stream is the plan's, with reading B as its two frames")
            self.assertEqual(c["frames"], b["frames"])
            self.assertEqual((stat["op"], stat["n"], stat["value"]), (OP_REG | REG_STAT, NONE, r.rec(3)["value"]))
            self.assertEqual(packets.write_problems(wr["stream"], {F}, ID_SENT), [])

    def test_the_frame_sent_holds_the_cells_as_the_design_set_them(self):
        """In the run `set` the RAM holds S2.3's code state 0: the frame that is read and sent back is not the frame the
        twin was given. And the RAM reads the same through the design afterwards (the list holds every reading to it)."""
        loaded, sets = self.loaded(), self.set()
        self.assertNotEqual(sets.rec(sets.write_at())["stream"], loaded.rec(loaded.write_at())["stream"])
        ram = st9.code(0)
        for addr, mem, far, word, bit, inv in sets.cells:
            if far == F:
                sent = sets.rec(sets.write_at())["stream"][AT_DATA + word] >> bit & 1
                self.assertEqual(sent, (ram[addr] >> mem & 1) ^ inv)

    def test_the_transfer_of_the_write_is_one_command_from_its_own_buffer(self):
        r = self.loaded()
        ws = [e for e in r.dmas if e[2] == f"src={WR_BUF | 1:08x}"]
        self.assertEqual(len(ws), 1)
        self.assertEqual(ws[0][3:], ["dst=ffffffff", f"slen={WORDS}", "dlen=0"])
        sent = [e for e in r.lines if e[0] == "STREAM" and len(e) == WORDS + 1]
        self.assertEqual(len(sent), 1)
        self.assertEqual([int(x, 16) for x in sent[0][1:]], r.rec(r.write_at())["stream"], "what reached the engine is what the record holds")

    def test_after_the_write_the_configuration_port_is_asked_before_the_design(self):
        r = self.loaded()
        order = r.order()
        at = order.index("WRITE")
        after = order[at + 1:]
        first_pl = after.index("pl")
        self.assertEqual(after[:first_pl].count("dma"), 5 + 4, "reading C is five transfers (the stream, the frames, the address register asked and "
                         "read, DESYNC) and STAT four (it reads no frame): all before the design is asked anything")
        before = order[:at]
        self.assertEqual(before[-11:], ["dma"] * 11, "readings A and B, five transfers each, and the write's own stand between the design and the write")
        self.assertEqual(before[-12], "pl")

    def test_nothing_is_written_to_the_design_by_the_write(self):
        r = self.loaded()
        self.assertFalse([1 for a, w, v in r.pl_log() if w and a == PL + 0x10], "the run `loaded` never writes the RAM's data")
        counts = [v for a, w, v in r.pl_log() if a == PL + 0x1C]
        self.assertEqual(set(counts), {0})
        self.assertEqual(len(counts), 7, "the count of writes is read in every set of readings: two a state, and one more in the state of the write")


def with_mark(entries: list, value: int, at_mark: int = 0) -> list:
    """The list with its `at_mark`-th write mark given another value."""
    out, seen = [], 0
    for k, a, v in entries:
        if k == st.A_MARK and v & 0xFF == st.MARK_WRITE:
            if seen == at_mark:
                v = value
            seen += 1
        out.append((k, a, v))
    return out


def refused(r: Run) -> bool:
    """Bad parameters: said so, and nothing of the device looked at."""
    return r.status == S_BAD_PARAMS and not r.touched() and r.written == []


class Refused(unittest.TestCase):
    """What stage 10 refuses before anything is touched."""

    def test_the_lists_of_s4_1_are_taken(self):
        self.assertEqual(Run(st.LOADED).status, S_DONE)

    def test_stage_9_takes_no_write_mark_and_none_of_the_words_of_stage_10(self):
        entries = st.accesses(st.LOADED, DESIGN)
        self.assertTrue(refused(Run(entries=entries, w2=9, w20=0, w21=0, w22=0, w23=0)), "a write mark in a list of stage 9")
        plain = st.accesses(st.NONE, DESIGN)
        self.assertEqual(Run(entries=plain, w2=9, w20=0, w21=0, w22=0, w23=0).status, S_DONE, "the same block without the mark and the words is a run of stage 9")
        for word in (20, 21, 22, 23):
            words = {"w20": 0, "w21": 0, "w22": 0, "w23": 0, f"w{word}": 1}
            self.assertTrue(refused(Run(entries=plain, w2=9, **words)), f"word {word} set in stage 9")

    def test_no_other_stage_takes_the_lists_as_a_run_that_writes(self):
        entries = st.accesses(st.LOADED, DESIGN)
        for stage in (1, 2, 3, 4, 5, 6, 7, 8, 11, 12):
            r = Run(entries=entries, w2=stage)
            self.assertEqual(r.written, [], f"stage {stage}")
            self.assertFalse([e for e in r.dmas if e[2] == f"src={WR_BUF | 1:08x}"], f"stage {stage}")

    def test_the_marks_and_the_count_of_writes(self):
        entries = st.accesses(st.LOADED, DESIGN)
        self.assertTrue(refused(Run(entries=entries, w20=0)), "a write mark, and the block of parameters says none")
        self.assertTrue(refused(Run(entries=entries, w20=2)), "one write mark, and the block of parameters says two")
        self.assertTrue(refused(Run(entries=entries, w20=129, wblk=block())), "more writes than the image allows")
        self.assertTrue(refused(Run(entries=with_mark(entries, st.MARK_WRITE | 1 << 8))), "a mark that names an entry the write list does not have")
        self.assertTrue(refused(Run(entries=with_mark(entries, st.MARK_WRITE | 0x7F << 8))))
        self.assertTrue(refused(Run(entries=with_mark(entries, 3))), "a mark of no kind")
        self.assertTrue(refused(Run(entries=with_mark(entries, st.MARK_WRITE | 1 << 31))))
        k = [i for i, e in enumerate(entries) if e[0] == st.A_MARK and e[2] == st.MARK_FRAMES][1]
        moved = [e for e in entries if not (e[0] == st.A_MARK and e[2] & 0xFF == st.MARK_WRITE)]
        moved.insert(k, st.mark_write(0))               # k: after the second state's frames (one entry before it is gone)
        self.assertTrue(refused(Run(entries=moved)), "a write after the frames of its state")
        offset = [((k_, 4, v) if (k_ == st.A_MARK and v & 0xFF == st.MARK_WRITE) else (k_, a, v)) for k_, a, v in entries]
        r = Run(entries=offset)
        self.assertTrue(r.status == S_BAD_PARAMS and r.written == [], "a write mark with an offset")

    def test_two_writes_in_one_state_and_in_two_are_taken(self):
        entries = st.accesses(st.LOADED, DESIGN)
        k = [i for i, e in enumerate(entries) if e[0] == st.A_MARK and e[2] & 0xFF == st.MARK_WRITE][0]
        two = entries[:k] + [st.mark_write(0), st.mark_write(1)] + entries[k + 1:]
        r = Run(entries=two, wblk=block(entries=((F, st.FLIP_NONE), (F, st.FLIP_NONE))))
        self.assertEqual((r.status, r.violations, r.written), (S_DONE, [], [(F, 202), (F, 202)]))
        self.assertEqual(r.n_records, 2 + 10 + 3 * len(READS) + 10)
        same = entries[:k] + [st.mark_write(0), st.mark_write(0)] + entries[k + 1:]
        self.assertEqual(Run(entries=same).written, [(F, 202), (F, 202)], "one entry of the write list may be used twice")

    def test_the_block(self):
        self.assertTrue(refused(Run(wblk=[0] + block()[1:])), "no magic word")
        self.assertTrue(refused(Run(wblk=[])), "no block at all, and a write on the list")
        for n in (0, 5, 0xFFFFFFFF):
            b = block(); b[1] = n
            self.assertTrue(refused(Run(wblk=b)), f"{n} addresses")
        for far in (LO - 1, HI, HI + 1, 0xFFFFFFFF):
            b = block(); b[2] = far; b[32] = far
            self.assertTrue(refused(Run(wblk=b)), f"an address {far:#x}: it or the one after it lies outside the envelope")
        b = block(); b[32] = F + 1
        self.assertTrue(refused(Run(wblk=b)), "a write at an address the block does not name")
        b = block(); b[31] = 0
        self.assertTrue(refused(Run(wblk=b)), "a block with no entry")
        b = block(); b[31] = 129
        self.assertTrue(refused(Run(wblk=b)), "more entries than the image allows")
        b = block(); b[6] = 9
        self.assertTrue(refused(Run(wblk=b)), "more places than the image allows")
        b = block(); b[6] = 1; b[7:10] = [F + 1, 3, 0xFFFFFFFF]
        self.assertTrue(refused(Run(wblk=b)), "a place at an address the block does not name")
        b = block(); b[6] = 1; b[7:10] = [F, 101, 0xFFFFFFFF]
        self.assertTrue(refused(Run(wblk=b)), "a place at a word the frame does not have")

    def test_the_image_s_bounds_where_what_lies_past_them_would_pass(self):
        """A count above the image's bound makes the prober read on past what the count is of. With an envelope that
        begins at zero, as the board's does, what lies there can be taken for an address the run may write — so each
        bound is asked with a block in which everything past it is as good as what is before it."""
        low = {"w3": 0}
        fars5 = block(); fars5[1] = 5                   # the fifth "address" is the count of places: 0, inside an envelope from 0
        self.assertTrue(refused(Run(wblk=fars5, **low)), "five addresses")
        self.assertEqual(Run(**low).status, S_DONE, "the same block with one address is taken with that envelope")
        nine = block(fars=(F, 1), places=((F, 3, 1),) * 8, entries=((1, st.FLIP_NONE),))
        nine[6] = 9                                     # the ninth "place" is (the count of entries = 1, the entry's address = 1, its flip): an address the block names
        self.assertTrue(refused(Run(wblk=nine, **low)), "nine places")
        many = block(entries=((F, st.FLIP_NONE),) * 128) + [F, st.FLIP_NONE]
        many[31] = 129
        self.assertTrue(refused(Run(wblk=many)), "129 writes on the list")
        self.assertEqual(Run(wblk=block(entries=((F, st.FLIP_NONE),) * 128)).status, S_DONE, "128 are taken")

    def test_a_place_of_another_address_allows_no_flip_at_this_one(self):
        b = block(fars=(F, F + 1), places=((F + 1, 3, 0xFFFFFFFF),), entries=((F, st.FLIP_NONE),))
        b[33] = 3 << 8 | 5
        self.assertTrue(refused(Run(wblk=b)))

    def test_a_flip_no_place_allows(self):
        for flip, places in ((3 << 8 | 5, ()), (3 << 8 | 5, ((F, 3, 0xFFFFFFDF),)), (3 << 8 | 5, ((F, 4, 0xFFFFFFFF),)), (101 << 8, ((F, 3, 0xFFFFFFFF),)),
                             (3 << 8 | 32, ((F, 3, 0xFFFFFFFF),)), (0x10000 | 3 << 8 | 5, ((F, 3, 0xFFFFFFFF),)), (0xFFFFFFFE, ((F, 3, 0xFFFFFFFF),))):
            b = block(places=((F, 0, 0),)) if not places else block(places=places)
            if not places:
                b[6] = 0
            b[33] = flip
            self.assertTrue(refused(Run(wblk=b)), f"flip {flip:#x} with places {places}")
        # S4.1's own blocks name no place: no flip can be asked for at all
        self.assertEqual(st.write_block([F], [], [(F, st.FLIP_NONE)])[6], 0)

    def test_the_idcode_word_of_the_block_of_parameters(self):
        self.assertTrue(refused(Run(w21=IDCODE)), "an IDCODE word with its four highest bits")

    def test_a_result_that_would_not_lie_in_its_area(self):
        entries = st.accesses(st.LOADED, DESIGN)
        k = [i for i, e in enumerate(entries) if e[0] == st.A_MARK and e[2] & 0xFF == st.MARK_WRITE][0]
        many = entries[:k] + [st.mark_write(0)] * 128 + entries[k + 1:]
        self.assertTrue(refused(Run(entries=many)), "128 writes are 640 records: with the reads of three states the area does not hold them")
        fewer = entries[:k] + [st.mark_write(0)] * 60 + entries[k + 1:]
        r = Run(entries=fewer)
        self.assertEqual((r.status, len(r.written), r.n_records), (S_DONE, 60, 2 + 10 + 3 * len(READS) + 300))
        self.assertLessEqual(r.total, 0x40000)


class Stops(unittest.TestCase):
    """Where a run with a write ends, and that nothing is written after it."""

    def test_a_gate_does_not_hold_and_nothing_is_sent(self):
        for creg, which in (("idcode:13722094", 1), ("idcode:03722091", 1), ("ctl0:00000401", 2), ("cor1:f0000100", 3), ("cor1:00000000", 3)):
            r = Run(creg=creg)
            w = r.write_at()
            self.assertEqual((r.status, r.written, r.stop_record), (S_STOP_WRITE | C_W_GATE, [], w), creg)
            self.assertEqual((r.rec(w)["code"], r.rec(w)["guard"]), (C_W_GATE, which), creg)
            self.assertEqual(r.n_records, w + 1)
            self.assertEqual(r.violations, [])
        self.assertEqual(Run(creg="idcode:f3722093").status, S_DONE, "the four highest bits of IDCODE are not held to anything")

    def test_reading_b_is_not_reading_a_and_nothing_is_sent(self):
        base = Run()
        n_frame_reads = len([e for e in base.dmas if e[2] == "src=ffffffff" and e[5] != "dlen=1"])
        # the frame reads up to the write: the reference, state 0's, then reading A, reading B
        a_read = 1 + len(READS) + 1
        for which, name in ((a_read + 1, "flip"),):
            r = Run(fault=f"{name}@{which}")
            w = r.n_records - 1
            self.assertEqual((r.status, r.written), (S_STOP_WRITE | C_W_UNSTABLE, []))
            self.assertEqual((r.rec(w)["code"], r.rec(w)["op"], r.rec(w - 1)["op"]), (C_W_UNSTABLE, OP_WREAD + 1, OP_WREAD))
            self.assertNotEqual(r.rec(w)["frames"], r.rec(w - 1)["frames"])
            self.assertFalse([x for x in r.recs() if x["kind"] == KIND_WRITE])
        self.assertGreater(n_frame_reads, a_read + 1)

    def test_the_second_frame_of_reading_b_is_not_that_of_reading_a(self):
        a_read = 1 + len(READS) + 1
        r = Run(fault=f"flip2@{a_read + 1}")
        last = r.n_records - 1
        self.assertEqual((r.status, r.written, r.rec(last)["code"]), (S_STOP_WRITE | C_W_UNSTABLE, [], C_W_UNSTABLE))
        self.assertEqual(r.rec(last)["frames"][0], r.rec(last - 1)["frames"][0])
        self.assertNotEqual(r.rec(last)["frames"][1], r.rec(last - 1)["frames"][1])

    def test_the_block_is_held_again_when_a_write_is_made(self):
        """The block changed after the prober held it to its form: the address of the write is no longer one the block
        names, or the flip no longer one a place allows. Nothing is sent."""
        for fault, reason in (("blkfar", 0x21), ("blkflip", 0x23)):
            r = Run(fault=fault)
            w = r.write_at()
            self.assertEqual((r.status, r.written, r.rec(w)["code"], r.rec(w)["guard"]), (S_STOP_WRITE | C_W_REFUSED, [], C_W_REFUSED, 1 << 8 | reason), fault)
            self.assertFalse([e for e in r.dmas if e[2] == f"src={WR_BUF | 1:08x}"])

    def test_a_flip_whose_bit_is_none_flips_nothing_and_is_refused(self):
        """The block changed after the prober held it to its form, and the flip of the write names bit 40 of a word: the
        buffer is built as reading B, no bit of it changed, and the bounds refuse it (docs/s4_plan.md, section 17)."""
        r = Run(fault="blkbit")
        w = r.write_at()
        self.assertEqual((r.status, r.written, r.rec(w)["code"], r.rec(w)["guard"], r.violations), (S_STOP_WRITE | C_W_REFUSED, [], C_W_REFUSED, 1 << 8 | 0x23, []))
        self.assertEqual(r.rec(w)["value"], 3 << 8 | 40, "the record names the flip the block had")
        b = r.rec(w - 1)["frames"]
        self.assertEqual(r.rec(w)["stream"][AT_DATA:AT_TAIL], b[0] + b[1], "the buffer is reading B, every bit")

    def test_a_write_mark_is_held_again_when_it_is_met(self):
        """The list of accesses changed after the prober held it to its form (docs/s4_plan.md, section 17): a write mark
        that the check at the start did not count, that stands after the frames of a state, that has an offset, or
        that names an entry the block does not have. The run ends there: nothing is read for the mark, nothing built,
        nothing sent, and no record is written for it."""
        clean = Run()
        entries = clean.entries
        k = [i for i, e in enumerate(entries) if e[0] == st.A_MARK and e[2] & 0xFF == st.MARK_WRITE][0]
        frames0 = [i for i, e in enumerate(entries) if e[0] == st.A_MARK and e[2] == st.MARK_FRAMES][0]
        self.assertLess(frames0, k, "the write of this list stands in the second state")
        w = clean.write_at()

        def stopped(r: Run, written: list, records: int, what: str) -> None:
            self.assertEqual((r.status, r.written, r.n_records, r.stop_record, r.n_anomalies, r.violations), (S_STOP_WRITE | C_W_MARK, written, records, 0xFFFFFFFF, 1, []), what)
            self.assertFalse([x for x in r.recs() if x["code"] == C_W_MARK], "no record carries the code")
            self.assertEqual(len([e for e in r.dmas if e[2] == f"src={WR_BUF | 1:08x}"]), len(written), what)
            self.assertEqual(r.uart.splitlines()[-1], "SM10 end status=%08x records=%08x anomalies=00000001 words=%08x" % (r.status, records, r.hb + records * REC))

        # one mark more than the start counted, after the write of the list: the write was made, the second is not begun
        r = Run(fault=f"accmark@{k + 3}")
        stopped(r, [(F, 202)], w + 3, "a second write mark")
        self.assertEqual([x["op"] for x in r.recs()[w - 2:]], [OP_WREAD, OP_WREAD + 1, 0, OP_WREAD + 2, OP_REG | REG_STAT], "the five records of the one write, and nothing after them")
        # the same before the write of the list, in the first state: it is the one write the run makes, and the list's own is not begun
        r = Run(fault=f"accmark@{frames0 - 3}")
        first = r.write_at()
        self.assertEqual((r.rec(first)["state"], r.rec(first)["code"]), (0, 0), "the mark that came first was the run's one write, and a write like any other")
        stopped(r, [(F, 202)], r.n_records, "the list's own mark, the second the run met")
        self.assertEqual(len([x for x in r.recs() if x["kind"] == KIND_WRITE]), 1)
        # a mark after the frames of a state; a mark with an offset; a mark that names an entry the block has not
        for fault, what in ((f"accmark@{frames0 + 3}", "after the frames of the first state"), (f"accoff@{k}", "with an offset"), (f"accentry@{k}", "naming entry 7"),
                            (f"blkn,accbeyond@{k}", "naming entry 200, the block saying it has 4096")):
            r = Run(fault=fault)
            stopped(r, [], r.n_records, what)
            self.assertFalse([x for x in r.recs() if x["kind"] == KIND_WRITE or x["op"] in (OP_WREAD, OP_WREAD + 1)], f"{what}: nothing was read for it")
        self.assertEqual(Run(fault=f"accentry@{k}").n_records, w - 2, "the records up to the mark, and none for it")

    def test_a_transfer_that_is_never_queued_because_the_status_is_gone(self):
        """Once the buffer of the write is built, INT_STS reads zero — PCFG_DONE gone, and every other bit with it: the
        transfer is not queued, the record has no status and no poll, and the run ends as it does when PCFG_DONE drops."""
        r = Run(fault="wgone@1")
        w = r.write_at()
        x = r.rec(w)
        self.assertEqual((r.status, r.written, r.n_records, r.stop_record), (S_STOP_INTERFACE | C_DONE_DROPPED, [], w + 1, w))
        self.assertEqual((x["code"], x["sts"], x["polls"], x["guard"], x["after"]), (C_DONE_DROPPED, 0, 0, 0, 0))
        self.assertFalse([e for e in r.dmas if e[2] == f"src={WR_BUF | 1:08x}"])
        b = r.rec(w - 1)["frames"]
        self.assertEqual(x["stream"][AT_DATA:AT_TAIL], b[0] + b[1], "the buffer was built and held, and stands in the record")

    def test_nothing_is_written_after_a_reading_of_the_design_that_was_not_as_it_must_be(self):
        """One reading of the design gives another value, in the readings just before the write: the run ends as a stop
        of the design, and the write is not made."""
        clean = Run()
        reads = [i for i, e in enumerate(clean.lines) if e[0] == "R" and PL <= int(e[1], 16) < PL + 0x1000]
        at_write = [i for i, e in enumerate(clean.lines) if e[0] == "WRITE"][0]
        before = len([i for i in reads if i < at_write])
        for n in (before, before - 5, before - 60):     # the counter (recorded only: the run goes on and writes), the count of writes, a reading of the shift registers
            r = Run(fault=f"plflip@{n}")
            if n == before:
                self.assertEqual((r.status, r.written), (S_DONE, [(F, 202)]), "a reading that is only recorded is held to nothing by the prober")
                continue
            self.assertEqual(r.status & 0xF00, S_STOP_PL, n)
            self.assertEqual(r.written, [], f"read {n}: a write was made after a reading that was not as it must be")
            self.assertFalse([x for x in r.recs() if x["kind"] == KIND_WRITE or x["op"] in (OP_WREAD, OP_WREAD + 1)], "nor were the frames read for it")

    def test_an_error_bit_that_shows_once_the_write_was_seen_done(self):
        clean = Run()
        d = [i for i, e in enumerate(clean.dmas) if e[2] == f"src={WR_BUF | 1:08x}"][0] + 1
        r = Run(fault=f"lateerr@{d}")
        w = r.write_at()
        self.assertEqual((r.status, r.rec(w)["code"], r.n_records), (S_STOP_INTERFACE | C_DEVERR, C_DEVERR, w + 1))
        self.assertEqual(r.written, [(F, 202)])
        order = r.order()
        self.assertNotIn("pl", order[order.index("WRITE"):], "the design is not asked after it")

    def test_an_error_bit_that_stood_before_a_transfer_is_not_cleared_by_this_stage(self):
        clean = Run()
        d = [i for i, e in enumerate(clean.dmas) if e[2] == f"src={WR_BUF | 1:08x}"][0] + 1
        r = Run(fault=f"preclear@{d}")
        w = r.write_at()
        self.assertEqual((r.status, r.rec(w)["code"], r.written), (S_STOP_INTERFACE | 0x24, 0x24, []), "the write is not queued over an error bit")
        r = Run(fault="preclear@20")                    # a read of a register before the first state
        self.assertEqual(r.status, S_STOP_INTERFACE | 0x24)

    def test_the_stage_waits_as_the_block_of_parameters_says(self):
        """The wait that touches no memory while a transfer runs (word 15), as in the stages before it: the twin is
        shown the count of polls only once a wait is over."""
        r = Run()
        watch = [int(e[2]) for e in r.lines if e[0] == "WATCH"]
        self.assertTrue(watch and set(watch) == {0}, "nothing is stored while a transfer runs")
        self.assertTrue(all(int(e[2]) >= 1 for e in r.lines if e[0] == "WATCHED"))
        loud = Run(w15=0)
        self.assertTrue(any(int(e[2]) for e in loud.lines if e[0] == "WATCH"), "with the wait as it was, the count moves while a transfer runs")

    def test_the_buffer_does_not_hold_what_was_written_to_it(self):
        """Every word of the buffer, by one bit: the write guard refuses a word that is not data, the bounds a word of
        either frame. Nothing is sent, and the record has the buffer as it stood."""
        for i in (0, 7, 8, 9, 11, 13, 14, 15, 17, 19, 20, 21, 22, 23, 60, 123, 124, 200, 224, 225, 226, 227, 230):
            r = Run(fault=f"wbuf@{i}")
            w = r.write_at()
            self.assertEqual((r.status, r.written, r.rec(w)["code"]), (S_STOP_WRITE | C_W_REFUSED, [], C_W_REFUSED), f"word {i}")
            self.assertNotEqual(r.rec(w)["guard"], 0)
            good = Run().rec(w)["stream"] if i == 0 else good
            self.assertEqual([j for j in range(WORDS) if r.rec(w)["stream"][j] != good[j]], [i])
            self.assertEqual(r.n_records, w + 1)
            self.assertFalse([e for e in r.dmas if e[2] == f"src={WR_BUF | 1:08x}"], f"word {i}: a transfer was queued")

    def test_what_comes_back_is_not_what_was_sent(self):
        for fault in ("wother@1", "wnext@1"):
            r = Run(fault=fault)
            c = r.n_records - 1
            self.assertEqual((r.status, r.rec(c)["code"], r.rec(c)["op"], r.stop_record), (S_STOP_WRITE | C_W_NOT_AS_SENT, C_W_NOT_AS_SENT, OP_WREAD + 2, c), fault)
            sent = r.rec(c - 1)["stream"][AT_DATA:AT_TAIL]
            got = r.rec(c)["frames"][0] + r.rec(c)["frames"][1]
            differ = [j for j in range(202) if got[j] != sent[j]]
            self.assertEqual(differ, [3] if fault == "wother@1" else [101 + 3], fault)
            self.assertEqual(r.written, [(F, 202)])

    def test_stat_after_the_write_is_another_word(self):
        r = Run(fault="wstat@1")
        last = r.n_records - 1
        self.assertEqual((r.status, r.rec(last)["code"], r.rec(last)["op"]), (S_STOP_WRITE | C_W_STAT, C_W_STAT, OP_REG | REG_STAT))
        self.assertEqual(r.rec(last)["value"], r.rec(3)["value"] | 1)

    def test_the_transfer_of_the_write_does_not_end_well(self):
        for fault, code in (("werr@1", C_DEVERR), ("wdrop@1", C_DONE_DROPPED), ("wtimeout@1", C_TIMEOUT)):
            r = Run(fault=fault)
            w = r.write_at()
            self.assertEqual((r.status, r.rec(w)["code"], r.n_records), (S_STOP_INTERFACE | code, code, w + 1), fault)
            self.assertEqual(r.rec(w)["stream"], Run().rec(w)["stream"], "the record has the stream that was sent")

    def test_after_any_stop_no_access_to_the_design_and_no_second_write(self):
        entries = st.accesses(st.LOADED, DESIGN)
        k = [i for i, e in enumerate(entries) if e[0] == st.A_MARK and e[2] & 0xFF == st.MARK_WRITE][0]
        end = [i for i, e in enumerate(entries) if e[0] == st.A_MARK and e[2] == st.MARK_FRAMES and i > k][0]
        between = entries[k + 1:end]                    # the readings the list has after its write: they stand between the two writes too
        two = entries[:k + 1] + between + [st.mark_write(0)] + entries[k + 1:]
        self.assertEqual(len(Run(entries=two).written), 2)
        for fault in ("wother@1", "wnext@1", "wstat@1", "werr@1", "wdrop@1", "wtimeout@1", "wbuf@30", "wram@1", "wsrl@1", "wcount@1"):
            r = Run(entries=two, fault=fault)
            self.assertNotEqual(r.status, S_DONE, fault)
            self.assertLessEqual(len(r.written), 1, f"{fault}: a second write was made")
            if fault not in ("wram@1", "wsrl@1", "wcount@1"):      # those three are found by the design's own readings, which must be made
                order = r.order()
                at = order.index("WRITE") if "WRITE" in order else len(order) - 1 - order[::-1].index("pl")
                self.assertNotIn("pl", order[at + 1:], f"{fault}: the design was asked after the stop")

    def test_the_design_reads_otherwise_after_the_write(self):
        for fault, what in (("wram@1", "a cell of the RAM"), ("wsrl@1", "an output of a shift register"), ("wcount@1", "the count of writes")):
            r = Run(fault=fault)
            self.assertEqual(r.status & 0xF00, S_STOP_PL, what)
            self.assertEqual(r.written, [(F, 202)])
            self.assertEqual(r.n_records, r.write_at() + 3, "the five records of the write are whole; the frames of the state were not read")

    def test_what_the_prober_does_not_see_and_the_record_shows(self):
        """A write that is not taken leaves the readings of S4.1 as they are (docs/s4_plan.md, section 14: S4.1 cannot
        show that anything was written); a bit of a frame further on, an edge of INIT, and CTL0 afterwards are the
        judge's to find, from what is recorded."""
        clean = Run()
        ignored = Run(fault="wignored@1")
        self.assertEqual(ignored.status, S_DONE)
        self.assertEqual([x["frames"] for x in ignored.recs()], [x["frames"] for x in clean.recs()])
        far = Run(fault="wfar@1")
        self.assertEqual(far.status, S_DONE)
        self.assertNotEqual([x["frames"] for x in far.recs()], [x["frames"] for x in clean.recs()])
        init = Run(fault="winit@1")
        w = init.write_at()
        self.assertEqual((init.status, init.rec(w)["after"] & 1, clean.rec(w)["after"] & 1), (S_DONE, 1, 0))
        ctl0 = Run(fault="wctl0@1")
        self.assertEqual(ctl0.status, S_DONE)
        self.assertNotEqual(regs(ctl0, ctl0.n_records - 6)[1], regs(ctl0, 1)[1])

    def test_bit_5_after_the_write_is_recorded_and_cleared_alone(self):
        r = Run(fault="wbit5@1")
        w = r.write_at()
        self.assertEqual((r.status, r.violations), (S_DONE, []))
        self.assertTrue(r.rec(w)["after"] & SEU_ERR)
        self.assertFalse(r.rec(w)["cleared"] & SEU_ERR)
        self.assertNotEqual(r.rec(w)["cleared"], 0xFFFFFFFF)
        self.assertEqual(Run().rec(w)["cleared"], 0xFFFFFFFF, "bit 5 did not show: nothing was cleared")
        self.assertIn(("W", 0xF800700C, SEU_ERR), r.accesses)

    def test_the_second_frame_of_a_write_written_too_changes_nothing(self):
        """The frame after the one written is sent as it was read (docs/s4_plan.md, section 4, point 2): a device that
        writes it leaves what was there."""
        r, clean = Run(fault="wpad@1"), Run()
        self.assertEqual(r.status, S_DONE)
        self.assertEqual([x["frames"] for x in r.recs()], [x["frames"] for x in clean.recs()])


class OneBit(unittest.TestCase):
    """The flip the image has from the start (S4.2's): one bit, at a place the block allows."""

    def lists(self, cell: int = 0):
        """Two writes in the middle state: the bit of one cell flipped, and flipped back. The readings between them
        hold the RAM to the cell changed."""
        addr, mem, far, word, bit, inv = [c for c in ram_map() if c[2] == F][cell]
        reg, srl = st9.registers(DESIGN), st9.srl_words(DESIGN)
        out: list = []

        def readings(ram):
            for a in range(st9.DEPTH):
                out.append((st.A_WRITE, reg["RAM_ADDR"], a)); out.append((st.A_EXPECT, reg["RAM_DATA"], ram[a]))
            for a in range(st9.SRL_DEPTH):
                out.append((st.A_WRITE, reg["SRL_ADDR"], a)); out.append((st.A_EXPECT, reg["SRL_DATA"], srl[a]))
            out.append((st.A_EXPECT, reg["WRITES"], 0))

        zero = st9.base()
        one = list(zero); one[addr] ^= 1 << mem
        readings(zero); out.append(st.mark_write(0)); readings(one); out.append(st.mark_write(1)); readings(zero)
        out.append((st.A_MARK, 0, st.MARK_FRAMES)); readings(zero); out.append((st.A_MARK, 0, st.MARK_END))
        flip = word << 8 | bit
        return out, block(places=((F, word, 1 << bit),), entries=((F, flip), (F, flip))), (word, bit)

    def test_one_bit_is_sent_changed_and_the_cell_follows_in_the_twin(self):
        entries, wblk, (word, bit) = self.lists()
        r = Run(entries=entries, wblk=wblk)
        self.assertEqual((r.status, r.violations, r.written), (S_DONE, [], [(F, 202), (F, 202)]))
        first, second = [i for i in range(r.n_records) if r.rec(i)["kind"] == KIND_WRITE]
        for w in (first, second):
            b, sent = r.rec(w - 1)["frames"], r.rec(w)["stream"][AT_DATA:AT_TAIL]
            was = b[0] + b[1]
            self.assertEqual([(j, was[j] ^ sent[j]) for j in range(202) if was[j] != sent[j]], [(word, 1 << bit)])
            self.assertEqual(r.rec(w)["value"], word << 8 | bit)
            self.assertEqual(r.rec(w + 1)["frames"][0] + r.rec(w + 1)["frames"][1], sent)
        self.assertEqual(r.rec(second + 1)["frames"], r.rec(first - 1)["frames"], "flipped back: the frame is as before the first write")

    def test_a_write_that_is_not_taken_is_seen_when_a_bit_is_changed(self):
        entries, wblk, _ = self.lists()
        r = Run(entries=entries, wblk=wblk, fault="wignored@1")
        self.assertEqual(r.status, S_STOP_WRITE | C_W_NOT_AS_SENT)
        self.assertEqual(len(r.written), 1)

    def test_the_place_must_allow_the_bit(self):
        entries, wblk, (word, bit) = self.lists()
        other = list(wblk); other[9] = 1 << ((bit + 1) % 32)
        self.assertTrue(refused(Run(entries=entries, wblk=other)))


if __name__ == "__main__":
    unittest.main()
