"""The board image of the prober: what a host run cannot show, and the values fixed before a board run."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import stage_designs  # noqa: E402
BUILD = ROOT / "build" / "prober"

# The plans of the twenty runs of BRAM.12 to BRAM.14 take a quarter of a minute to make, and the tests ask for the sets
# some hundreds of times in one run of the suite, each time in a process of its own. So the plans are kept beside the
# sets, under a key of everything they are made from — every program under host/, the design's record, the census and
# the table — and made anew where the key is another. A test of the write side holds every set to the plan of its run
# made there and then (tests/test_bramw_host.py), so a plan kept wrongly does not pass for one.
OF_A_PLAN_W = ("states", "reads", "entries", "may_write", "writes", "write", "cells", "clock_stopped_for_a_write", "second_frame", "content", "acc", "wblk",
               "records", "result_words")


def key_w(design: dict, census: dict, table, sources: list[Path] | None = None) -> str:
    """One word for everything a plan of the write side is made from."""
    h = hashlib.sha256()
    for path in sorted((ROOT / "host").glob("*.py")) if sources is None else sources:
        raw = path.read_bytes()
        h.update(f"{path.name}\0{len(raw)}\0".encode() + raw)
    for part in (json.dumps(design, sort_keys=True).encode(), json.dumps(census, sort_keys=True).encode(), bytes(memoryview(table))):
        h.update(f"{len(part)}\0".encode() + part)
    return h.hexdigest()


def kept(path: Path, key: str, make):
    """What `make` gives: read from the file where it was kept under this key, else made and kept under it."""
    import pickle
    try:
        was = pickle.loads(path.read_bytes())
        if isinstance(was, dict) and was.get("key") == key:
            return was["made"]
    except Exception:                                     # no file, or one that cannot be read: made anew
        pass
    made = make()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(pickle.dumps({"key": key, "made": made}))
    tmp.replace(path)
    return made
DEVICE_ADDRESSES = {0xF8007000, 0xF800700C, 0xF8007014, 0xF8007018, 0xF800701C, 0xF8007020, 0xF8007024, 0xF8007080,
                    0xE000102C, 0xE0001030, 0xE0001000}
# S2.1 (docs/s2_plan.md, section 7): four registers of the SLCR, read as gates and never written. Until 2026-11-20 the
# image held no address of the SLCR at all.
SLCR_READ = {0xF8000900, 0xF8000240, 0xF8000170, 0xF800010C}
# constants that are data, not addresses: status masks, configuration words, the sentinel, the two magics, the PCAP endpoint
# (0x00F4D844: the error bits with D_P_DONE and PCFG_DONE — the three tests that end the quiet wait, made in one)
CONSTANTS = {0x00F4C840, 0x00F4F840, 0x00F4D844, 0x28006000, 0x28002001, 0x30002001, 0x30008001, 0x480000CA, 0xAA995566,
             0xA5A55A5A, 0x31504D53, 0x31524D53, 0xFFFFFFFF}
# S2.0 and S2.1: the three read headers (IDCODE, CTL0, STAT); the magic of the PL block; the sentinel's complement, one
# of the four words written to the design's scratch register; and the list of the design's registers the prober may
# write, one bit an offset (0x04, 0x0c, 0x10, 0x14)
CONSTANTS_S2 = {0x28018001, 0x2800A001, 0x2800E001, 0x4C504D53, 0x5A5AA5A5, 0x00111010}
# S2.2: which words of the parameter block stage 8 has a use for, one bit a word (P8_USED)
CONSTANTS_S2_2 = {0xF70382BF}
# S2.3: the words stage 9 has a use for (P9_USED); and the image's bound on what a run of that stage may write — the four
# registers above and the shift registers' data (PL_WRITABLE9; offset 0x18: a write there is a shift, and no set of S2.3
# names it — tests/test_prober_s2_3.py), and that bound's complement, with which the block's word is held to it
CONSTANTS_S2_3 = {0xF70D82BF, 0x01111010, 0xFEEEEFEF}
# S3.0 (docs/s3_plan.md, section 5): the read header of COR0
CONSTANTS_S3_0 = {0x28012001}
# S4 (docs/s4_plan.md, sections 6 and 14): the read header of COR1; the three words of a write that no read has — the
# header that writes the IDCODE register, the FDRI header of count 0, the type-2 header with the words of two frames;
# the words of the parameter block stage 10 has a use for (P10_USED); the magic of the write block
CONSTANTS_S4 = {0x2801C001, 0x30018001, 0x30004000, 0x500000CA, 0xF7FD82BF, 0x31574D53}
# S4.4e, round 2 (docs/s4_plan.md, section 69): the magic of the write block's second form
CONSTANTS_S4_4E = {0x32574D53}
# BRAM.15 (docs/bram_plan.md, section 51): the magic of the write block's third form; the complement of the bound on what
# a run of stage 10 may write, which now has the bit that lets a bit be sent other than it reads (0x81111010); and the two
# masks a place's second word is held to — everything but the word's number and the kind of the second form, and of the third
CONSTANTS_BRAM_15 = {0x33574D53, 0x7EEEEFEF, 0xFFFFFE00, 0xFFFFFC00}
# and one register more that is read and never written: the control word of the L2 cache, a gate of every stage
L2_READ = {0xF8F02100}
# and the buffer a write is built in, checked in and sent from: 231 words above the prober's four areas. The write guard
# reads it word by word at fixed places, so the compiler holds addresses inside it; the one past its end is a loop's
# bound; the buffer's address with the low bit set is the source of the write's one transfer
WRITE_BUFFER = range(0x10400000, 0x10400000 + 4 * 231 + 1)
PL_BASE = 0x40000000


class Image(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "all"], check=True)
        stage_designs.stage()                           # build/ made ready: with the image and the sets, the two designs where they are missing (section 24)
        cls.dis = (BUILD / "prober.dis").read_text()
        cls.size = (BUILD / "prober.size").read_text()
        cls.bin = (BUILD / "prober.bin").read_bytes()
        rows = re.findall(r"^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s+(.*)$", cls.dis, re.M)
        cls.insns = [text.strip() for _, text in rows if not text.strip().startswith(".word")]
        cls.literals = [int(word, 16) for word, text in rows if text.strip().startswith(".word")]
        cls.literals_at = {int(at, 16): int(word, 16) for at, word, text in re.findall(r"^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.*)$", cls.dis, re.M)
                           if text.strip().startswith(".word")}

    def test_the_entry_is_the_first_instruction_at_the_load_address(self) -> None:
        self.assertIn("02000000 <selfmap_entry>:", self.dis)

    def test_no_section_needs_startup_code(self) -> None:
        sections = {line.split()[0] for line in self.size.splitlines() if line.startswith(".")}
        self.assertEqual(sections - {".ARM.attributes"}, {".text", ".rodata"}, "a .data or .bss section would need initialising")

    def test_r9_is_read_once_and_never_written(self) -> None:
        r9 = [i for i in self.insns if re.search(r"\b(r9|sb)\b", i.split("@")[0])]
        self.assertEqual(len(r9), 1, r9)
        self.assertRegex(r9[0], r"^mov\s+r\d+, (r9|sb)$")

    def test_no_privileged_or_coprocessor_instruction_but_the_one_sctlr_read(self) -> None:
        mnemonics = [i.split()[0] for i in self.insns]
        for forbidden in ("mcr", "msr", "cps", "cpsid", "cpsie", "svc", "smc", "wfi", "wfe", "bkpt", "ldc", "stc"):
            self.assertNotIn(forbidden, mnemonics)
        self.assertFalse([m for m in mnemonics if re.match(r"^(v|f)[a-z]", m)], "floating point: U-Boot leaves the VFP off")
        mrc = [i for i in self.insns if i.startswith("mrc")]
        self.assertEqual(len(mrc), 1, mrc)
        self.assertRegex(mrc[0].replace("\t", " "), r"^mrc\s+15, 0, r\d+, cr1, cr0, \{0\}")

    def body(self, name: str) -> list[str]:
        """The instructions of one function, in order, comments and literal words dropped."""
        text = self.dis.split(f"<{name}>:\n", 1)[1].split("\n\n", 1)[0]
        rows = [line.split("\t", 2)[2].split("@")[0].strip() for line in text.splitlines() if line.count("\t") >= 2]
        return [" ".join(r.split()) for r in rows if not r.startswith(".word")]

    def test_the_wait_that_stores_nothing_touches_no_memory_while_the_transfer_runs(self) -> None:
        """Section 20. Read from the machine code, since no result can show it: from the write that queues the command
        to the way out of the loop there is no store and nothing addressed through the stack pointer; the one load
        through a register is the limit, made only when a place to read it from was passed."""
        b = self.body("queue_and_wait_quiet")
        self.assertRegex(b[0], r"^push \{")
        queue = [i for i, x in enumerate(b) if x.startswith("bl ") and "<hal_wr>" in x]
        self.assertEqual(len(queue), 1, "one register write: the one that queues the command")
        stores = [i for i, x in enumerate(b) if re.match(r"^(str|stm|push)", x)]
        self.assertEqual(len(stores), 2, "the registers saved on entry, the count stored on the way out")
        self.assertEqual(stores[0], 0)
        self.assertRegex(b[stores[1]], r"^str r\d, \[r\d\]$")
        self.assertRegex(b[stores[1] + 1], r"^pop \{.*pc\}$")
        back = [i for i, x in enumerate(b) if re.match(r"^b(cc|ne|eq|hi|ls|cs)? ", x) and f"<queue_and_wait_quiet+" in x
                and int(x.split("+0x")[1].rstrip(">"), 16) // 4 < i]
        self.assertEqual(len(back), 1, "one loop")
        self.assertLess(queue[0], back[0]); self.assertLess(back[0], stores[1], "the store comes after the loop")
        waiting = b[queue[0]:stores[1]]
        self.assertFalse([x for x in waiting if re.search(r"\bsp\b|\bfp\b|\[r1[0-5]", x)], "nothing through the stack pointer")
        loads = [x for x in waiting if x.startswith("ld")]
        self.assertEqual(sorted(re.sub(r"#\d+", "#N", x) for x in loads), ["ldr r0, [pc, #N]", "ldrne r3, [r5]"],
                         "the address of the status register, from the code; and the limit, if a place was given")
        self.assertIn("cmp r5, #0", waiting[waiting.index("ldrne r3, [r5]") - 1])
        self.assertEqual([x for x in waiting if x.startswith("bl ")][1:], ["bl 2000020 <hal_rd>"], "and the only call polls the status register")

    def test_the_wait_as_it_was_and_the_slot_the_quiet_one_is_given(self) -> None:
        """The transfer between the two barriers (dma_between, which was dma() until BRAM.15): its own loop still makes
        two stores through registers and one load from the caller's stack on every poll; the place handed to the quiet
        wait for the limit is that same slot, and only for the variant that asks."""
        b = self.body("dma_between")
        pushed = len(re.match(r"^push \{(.*)\}$", b[0]).group(1).split(","))
        slot = f"[sp, #{4 * pushed}]"                      # the first argument passed on the stack: the poll limit
        target = lambda i: int(b[i].split("+0x")[1].rstrip(">"), 16) // 4  # noqa: E731
        back = [i for i, x in enumerate(b) if x.startswith("b ") and "<dma_between+" in x and target(i) < i]
        last = max(back, key=target)                       # the others jump back to the common way out, which lies before the loop
        self.assertEqual([i for i in back if target(i) == target(last)], [last], "one loop")
        loop = b[target(last): last]
        self.assertLess(len(loop), 20)
        self.assertEqual(loop[1], "bl 2000020 <hal_rd>")
        self.assertEqual([re.sub(r"r\d", "rX", x) for x in loop if x.startswith("str")], ["str rX, [rX]", "str rX, [rX]"])
        self.assertEqual([x.split(", ", 1)[1] for x in loop if x.startswith("ldr") and "[pc" not in x], [slot])
        call = [i for i, x in enumerate(b) if "<queue_and_wait_quiet>" in x]
        self.assertEqual(len(call), 1)
        prev = max(i for i, x in enumerate(b[:call[0]]) if x.startswith("bl "))
        self.assertIn("<hal_wr>", b[prev], "the register write before it (the source length; the wait itself queues the command)")
        before = b[prev + 1: call[0]]
        self.assertTrue([x for x in before if re.match(r"^cmp r\d, #1$", x)], "the choice of the wait, in whichever register the compiler keeps it")
        self.assertIn(f"addeq r1, sp, #{4 * pushed}", before, "the variant that still loads the limit is given the slot dma()'s own loop reads")
        self.assertTrue([x for x in before if re.match(r"^movne r1, r\d$", x)], "the other is given none")

    def test_a_barrier_stands_before_every_transfer_and_after_it(self) -> None:
        """BRAM.15 (docs/bram_plan.md, section 51.3). Read from the machine code. The barrier is one instruction, in the
        door of its own; that door is called from one function, twice: before the call of the transfer and after it,
        with nothing else called between. The transfer is called from nowhere else, and the two places where a command
        is queued — the write of the destination length — lie in it and in the quiet wait it calls. So no command is
        queued but between the two."""
        self.assertEqual(self.body("hal_sync"), ["dsb sy", "bx lr"])
        self.assertEqual([i for i in self.insns if re.match(r"^(dsb|dmb|isb)\b", i)], ["dsb\tsy"], "one barrier in the image")
        rows = re.findall(r"^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(.*)$", self.dis, re.M)
        who = lambda name: [self.function_of(int(at, 16)) for at, text in rows if re.search(rf"\bbl\s+[0-9a-f]+ <{name}>", text)]  # noqa: E731
        self.assertEqual(who("hal_sync"), ["dma", "dma"])
        self.assertEqual(who("dma_between"), ["dma"])
        self.assertEqual(who("queue_and_wait_quiet"), ["dma_between"])
        calls = [x.split("<")[1].rstrip(">") for x in self.body("dma") if x.startswith("bl ")]
        self.assertEqual(calls, ["hal_sync", "dma_between", "hal_sync"])
        queued = sorted({self.function_of(a) for a, v in self.literals_at.items() if v == 0xF8007024})
        self.assertEqual(queued, ["dma_between", "queue_and_wait_quiet"], "who holds the address of the register whose write queues a command")
        self.assertGreater(len(who("dma")), 5, "and the reads and the write come to it")
        self.assertFalse([f for f in who("dma") if f in ("dma", "dma_between", "queue_and_wait_quiet")])

    def test_the_l2_cache_s_word_is_read_in_one_place_and_never_written(self) -> None:
        """BRAM.15 (section 51.4). Read from the machine code: the address is one literal, in the function of the gate,
        which calls the door that reads and no other."""
        at = [self.function_of(a) for a, v in self.literals_at.items() if v in L2_READ]
        self.assertEqual(at, ["gate_l2"])
        self.assertEqual([x.split("<")[1].rstrip(">") for x in self.body("gate_l2") if x.startswith("bl ")], ["hal_rd"])
        rows = re.findall(r"^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(.*)$", self.dis, re.M)
        other = [text for at, text in rows if not text.strip().startswith(".word") and re.search(r"@ 0xf8f0[0-9a-f]{4}\b", text)
                 and int(re.search(r"@ (0x[0-9a-f]+)", text).group(1), 16) not in L2_READ]
        self.assertFalse(other, "no other address of the cache's controller is formed by an instruction")

    def test_every_literal_in_the_image_is_accounted_for(self) -> None:
        """Each word the compiler placed in a literal pool is one of: an address inside the image, an address inside
        the prober's four DDR areas, a device register on the list, or a known data constant. Nothing else. Since
        S2.1 the list has four registers of the SLCR (read only: the next test), and the image reaches into the PL —
        through one place, which the test after that holds. Since S4 there is a fifth area, the buffer of a write."""
        self.assertGreater(len(self.literals), 20)
        for value in self.literals:
            ok = (0x02000000 <= value < 0x02008000 or 0x10000000 <= value < 0x10400000
                  or value in DEVICE_ADDRESSES or value in SLCR_READ or value in CONSTANTS or value in CONSTANTS_S2 or value in CONSTANTS_S2_2
                  or value in CONSTANTS_S2_3 or value in CONSTANTS_S3_0 or value in CONSTANTS_S4 or value in CONSTANTS_S4_4E or value in WRITE_BUFFER
                  or value in CONSTANTS_BRAM_15 or value in L2_READ)
            self.assertTrue(ok, f"{value:#010x} is not accounted for")
        pl = [f"{v:#010x}" for v in self.literals if 0x40000000 <= v < 0xC0000000
              and v not in CONSTANTS | CONSTANTS_S2 | CONSTANTS_S2_2 | CONSTANTS_S2_3 | CONSTANTS_S3_0 | CONSTANTS_S4 | CONSTANTS_S4_4E | CONSTANTS_BRAM_15]
        self.assertFalse(pl, "no word of a literal pool is an address in the PL: the few that lie in that range are the data constants above")

    def function_of(self, address: int) -> str:
        starts = [(int(a, 16), name) for a, name in re.findall(r"^([0-9a-f]{8}) <(\w+)>:", self.dis, re.M)]
        return max((a, name) for a, name in starts if a <= address)[1]

    def test_an_address_in_the_slcr_or_the_pl_is_formed_in_one_place_each(self) -> None:
        """Read from the machine code. The base of the PL is formed by one instruction, in the function that gives
        an address of the PL or refuses to (since stage 9 it is asked from two places: by the function every access to
        the PL goes through, and by the check of a list before anything is touched); an address of the SLCR comes from one literal in each function that makes the four gate
        reads (the compiler derives the other three from it) — since S4 there are two such functions, the stages 2 to 7
        being no longer compiled into the one the stages 8 to 10 are in, and since BRAM.15 three, stage 8 being compiled
        into one of its own — and none writes any of them: every write it
        makes to a device register goes through hal_wr with an address that is not of the SLCR — which the twin's log
        holds for every run (tests/test_prober_s2.py)."""
        rows = re.findall(r"^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(.*)$", self.dis, re.M)
        pl = [(int(at, 16), text) for at, text in rows if re.search(r"#1073741824|0x40000000", text) and not text.strip().startswith(".word")]
        self.assertEqual(len(pl), 1, pl)
        self.assertEqual(self.function_of(pl[0][0]), "pl_addr")
        calls = [self.function_of(int(at, 16)) for at, text in rows if re.search(r"\bbl\s+[0-9a-f]+ <pl_addr>", text)]
        self.assertEqual(sorted(calls), ["pl_access", "sm_run"], "who asks for an address of the PL: the access, and stage 9's check of its list (the stages are compiled into sm_run)")
        self.assertRegex(pl[0][1].split("@")[0].strip(), r"^add\s+(r\d+|sl|fp|ip), (r\d+|sl|fp|ip), #1073741824$")   # a register by number or by its other name
        slcr = [int(at, 16) for at, text in rows if text.strip().startswith(".word") and int(text.split()[1], 16) in SLCR_READ]
        self.assertEqual(sorted(self.function_of(a) for a in slcr), ["run_s2", "run_s8", "sm_run"], [f"{a:#x}" for a in slcr])
        self.assertEqual({self.literals_at[a] for a in slcr}, {0xF800010C}, "the same one word in each; the other three are derived from it")
        other = [text for at, text in rows if not text.strip().startswith(".word") and re.search(r"@ 0xf8000[0-9a-f]{3}\b", text)
                 and int(re.search(r"@ (0x[0-9a-f]+)", text).group(1), 16) not in SLCR_READ | {0xF8000000}]
        self.assertFalse(other, "no other address of the SLCR is formed by an instruction")

    def test_a_write_is_built_checked_and_sent_from_one_place(self) -> None:
        """S4 (docs/s4_plan.md, section 7). Read from the machine code: the words of a write are made by two functions
        and held by one, each called from one place, in the function the stages 8 to 10 are compiled into; the
        buffer's address as the source of a transfer is one literal, there; and the functions of the read-only
        stages that are their own — the stages 2 to 7, the walk's operation, the reads — call none of the three."""
        rows = re.findall(r"^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(.*)$", self.dis, re.M)
        for name in ("sm_write_head", "sm_write_tail", "sm_guard_write"):
            calls = [self.function_of(int(at, 16)) for at, text in rows if re.search(rf"\bbl\s+[0-9a-f]+ <{name}>", text)]
            self.assertEqual(calls, [] if name == "sm_write_tail" else ["sm_run"], name)   # the six words of the tail are put where they are used: no call
        source = [int(at, 16) for at, text in rows if text.strip().startswith(".word") and int(text.split()[1], 16) == 0x10400001]
        self.assertEqual([self.function_of(a) for a in source], ["sm_run"], "the write buffer as the source of a transfer")
        inside = [(self.function_of(int(at, 16)), int(text.split()[1], 16)) for at, text in rows if text.strip().startswith(".word")
                  and int(text.split()[1], 16) in WRITE_BUFFER]
        self.assertEqual({f for f, _ in inside}, {"sm_run", "sm_guard_write"}, "no other function holds an address of the write buffer")
        heads = [(self.function_of(int(at, 16)), int(text.split()[1], 16)) for at, text in rows if text.strip().startswith(".word")
                 and int(text.split()[1], 16) in (0x30018001, 0x30004000, 0x500000CA)]
        self.assertEqual({f for f, _ in heads}, {"sm_write_head", "sm_guard_write"}, "the three words only a write has: made in one function, held in one")

    def test_expected_values_are_written_for_the_board_run(self) -> None:
        known = json.loads((ROOT / "data" / "known_frames_17A6.json").read_text())
        params = [0] * 32
        params[0:10] = [0x31504D53, 1, 1, 0xB98, 0xB9A, 0xB99, 3, 3, 4, 0x00200000]
        params[16:19] = [0xB98, 0xB99, 0xB9A]
        records = 1 + 3 * 3 + 1
        expected = {
            "stage": "S1a", "image": "prober.bin", "image_bytes": len(self.bin),
            "image_sha256": hashlib.sha256(self.bin).hexdigest(), "image_crc32": f"{zlib.crc32(self.bin) & 0xFFFFFFFF:08x}",
            "load_address": "0x02000000", "result_address": "0x10000000", "param_address": "0x10100000",
            "pl_design": known["pl_design"],
            "params": [f"{w:08x}" for w in params],
            "records": records, "result_words": 64 + records * 266,
            "console": ["SM1 start", "SM1 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (records, 64 + records * 266)],
            "return_code": 0,
            "frames": {far: v["frame_sha256"] for far, v in known["frames"].items()},
        }
        (BUILD / "expected.json").write_text(json.dumps(expected, indent=1) + "\n")
        # stage 2 (S1b.0): the same image; one frame at 0xb98, one at 0xb99, three from 0xb98, each followed by a FAR read
        p2 = [0] * 32
        p2[0:10] = [0x31504D53, 1, 2, 0xB98, 0xB9A, 0xB99, 3, 3, 4, 0x00200000]
        p2[10] = 1 | 1 << 4 | 3 << 8
        p2[16:19] = [0xB98, 0xB99, 0xB98]
        e2 = dict(expected, stage="S1b.0", params=[f"{w:08x}" for w in p2], result_words=64 + records * 480,
                  console=["SM2 start", "SM2 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (records, 64 + records * 480)])
        (BUILD / "expected_s1b0.json").write_text(json.dumps(e2, indent=1) + "\n")
        # stage 3 (S1b.0b): the same image again. Eight operations on the known frames — one frame (as in S1b.0), the pad
        # alone, no read at all, two frames — to see what the FAR register holds after each. Count 0 is the pad alone, 15 no read.
        ops3 = [(0xB98, 1), (0xB98, 0), (0xB98, 15), (0xB99, 0), (0xB98, 2), (0xB9A, 0), (0xB99, 15), (0xB98, 0)]
        p3 = [0] * 32
        p3[0:10] = [0x31504D53, 1, 3, 0xB98, 0xB9A, 0xB99, len(ops3), 3, 24, 0x00200000]      # budget: every target read may be anomalous
        for k, (far, n) in enumerate(ops3):
            p3[16 + k] = far
            p3[10 + k // 8] |= n << (4 * (k % 8))
        rec3 = 1 + len(ops3) * 3 + 1
        e3 = dict(expected, stage="S1b.0b", params=[f"{w:08x}" for w in p3], records=rec3, result_words=64 + rec3 * 480,
                  console=["SM3 start", "SM3 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec3, 64 + rec3 * 480)])
        (BUILD / "expected_s1b0b.json").write_text(json.dumps(e3, indent=1) + "\n")
        # stage 4 (S1b.1): the walk of the column of the known frames, from its minor 0, twice. How many records there
        # will be is what the run is to find out, so no record count, size or console line is fixed here.
        p4 = [0] * 32
        p4[0:10] = [0x31504D53, 1, 4, 0xB80, 0xBFF, 0xB99, 1, 2, 0, 0x00200000]
        p4[12], p4[13], p4[16] = 64, 16, 0xB80                      # at most 64 frames a pass; the reference every 16; the start
        e4 = {k: v for k, v in expected.items() if k not in ("records", "result_words", "console", "frames")}
        e4.update(stage="S1b.1", params=[f"{w:08x}" for w in p4])
        (BUILD / "expected_s1b1.json").write_text(json.dumps(e4, indent=1) + "\n")
        # S1b.1 with the wait that touches no memory while a transfer runs (docs/s1b_plan.md, sections 22 and 23): the
        # walk's own parameter block with that wait chosen in word 15, and nothing else changed
        p4r = list(p4); p4r[15] = 2 << 8
        # S1b.2 (docs/s1b_plan.md, section 25): the walk in a chain of runs along the row. The envelope is every address
        # whose block type, half and row fields are zero (UG470's layout of the address word); the reference frame, the
        # passes, the limit and the wait are those of s1b1r. The starting address is the one word that differs from run
        # to run: this file holds the first run's, address 0; the run script puts in each later one.
        p5 = list(p4r); p5[3], p5[4], p5[16] = 0x00000000, 0x0001FFFF, 0x00000000
        (BUILD / "expected_s1b2.json").write_text(json.dumps(dict(e4, stage="S1b.2, one run of the chain", params=[f"{w:08x}" for w in p5]), indent=1) + "\n")
        # S1b.3a (docs/s1b_plan.md, section 35): one run of the walk across the end of the row. s1b2's set with the
        # envelope widened to block type 0 whole, one standstill a pass allowed (word 10), and the start fixed at the
        # last frame of the chain's last accepted run. Nothing of it is given at run time.
        p6 = list(p5); p6[4], p6[10], p6[16] = 0x007FFFFF, 1, 0x00001B80
        (BUILD / "expected_s1b3a.json").write_text(json.dumps(dict(e4, stage="S1b.3a, one run across the end of the row", params=[f"{w:08x}" for w in p6]), indent=1) + "\n")
        # S1b.3 (docs/s1b_plan.md, section 38): the chain over block type 0. s1b3a's set with the start given at run
        # time by the chain; this file holds the first run's, address 0.
        p7 = list(p6); p7[16] = 0x00000000
        (BUILD / "expected_s1b3.json").write_text(json.dumps(dict(e4, stage="S1b.3, one run of the chain over block type 0", params=[f"{w:08x}" for w in p7]), indent=1) + "\n")
        # S1b.4a (docs/s1b_plan.md, section 46): one run of the walk into block type 1. s1b3's set with two words
        # changed: the start fixed at the address the device named after the last frame of block type 0, and the
        # envelope's upper end at the last address whose block type field is 1 (UG470's layout of the address word).
        # The envelope still begins at 0: the prober wants the reference frame inside it. Nothing is given at run time.
        p8 = list(p7); p8[4], p8[16] = 0x00FFFFFF, 0x00800000
        (BUILD / "expected_s1b4a.json").write_text(json.dumps(dict(e4, stage="S1b.4a, one run into block type 1", params=[f"{w:08x}" for w in p8]), indent=1) + "\n")
        # S1b.4 (docs/s1b_plan.md, section 49): the chain over block type 1. s1b4a's parameter block word for word; what
        # differs is that the run script takes its starting address at run time, from the chain. This file holds the
        # first run's: the address the device named after block type 0.
        p9 = list(p8)
        (BUILD / "expected_s1b4.json").write_text(json.dumps(dict(e4, stage="S1b.4, one run of the chain over block type 1", params=[f"{w:08x}" for w in p9]), indent=1) + "\n")
        # S1b.5a (docs/s1b_plan.md, section 58): one run of the walk into block type 2. s1b4a's set with two words
        # changed: the start fixed at the address the device named after the last frame of block type 1, and the
        # envelope's upper end at the last address whose block type field is 2. Nothing is given at run time.
        p10 = list(p8); p10[4], p10[16] = 0x017FFFFF, 0x01000000
        (BUILD / "expected_s1b5a.json").write_text(json.dumps(dict(e4, stage="S1b.5a, one run into block type 2", params=[f"{w:08x}" for w in p10]), indent=1) + "\n")
        # S1b.5 (docs/s1b_plan.md, section 62): the chain over block type 2. s1b5a's parameter block word for word; what
        # differs is that the run script takes its starting address at run time, from the chain. This file holds the
        # first run's: the address the device named after block type 1.
        p11 = list(p10)
        (BUILD / "expected_s1b5.json").write_text(json.dumps(dict(e4, stage="S1b.5, one run of the chain over block type 2", params=[f"{w:08x}" for w in p11]), indent=1) + "\n")
        # S1b.6a (docs/s1b_plan.md, section 65): one run of the walk at the address the device named after the last
        # frame of block type 2. s1b5a's set with two words changed: the start fixed at that address, and the
        # envelope's upper end at the last address whose block type field is 3. Nothing is given at run time.
        p12 = list(p10); p12[4], p12[16] = 0x01FFFFFF, 0x01800000
        (BUILD / "expected_s1b6a.json").write_text(json.dumps(dict(e4, stage="S1b.6a, one run at the address named after block type 2", params=[f"{w:08x}" for w in p12]), indent=1) + "\n")
        (BUILD / "expected_s1b1r.json").write_text(json.dumps(dict(e4, stage="S1b.1, quiet wait", params=[f"{w:08x}" for w in p4r]), indent=1) + "\n")
        # S1b.2b (docs/s1b_plan.md, section 29): the end of the row, by the table-driven stage in its stage-5 form with
        # the wait that touches no memory. The addresses are the last ones the device named in the row (S1b.2, run 30);
        # none above 0x1ba9 is written, and no read asks for more than three frames. Fixed tables: nothing is given at
        # run time.
        #   s1b2e: at each of 0x1ba6..0x1ba9 the pad alone, and the pad and one, two, three frames; each three times.
        #   s1b2c: column 55 again, 0x1b80..0x1ba9 in fourteen reads of three frames; each twice.
        for name, what, ops, repeats in (("s1b2e", "S1b.2b, the end of the row", [(0x1BA6 + k // 4, k % 4) for k in range(16)], 3),
                                         ("s1b2c", "S1b.2b, column 55 again", [(0x1B80 + 3 * k, 3) for k in range(14)], 2)):
            pe = [0] * 32
            pe[0:10] = [0x31504D53, 1, 5, 0x00000000, 0x0001FFFF, 0xB99, len(ops), repeats, 0, 0x00200000]   # no anomaly is budgeted for
            for k, (far, n) in enumerate(ops):
                pe[16 + k] = far
                pe[10 + k // 8] |= n << (4 * (k % 8))
            pe[15] = 2 << 8                                             # the wait that touches no memory; no extra stack
            rec_e = 1 + len(ops) * repeats + 1
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e4, stage=what, params=[f"{w:08x}" for w in pe], records=rec_e, result_words=64 + rec_e * 480,
                console=["SM5 start", "SM5 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec_e, 64 + rec_e * 480)]), indent=1) + "\n")
        # two parameter sets for stage 2, to count frame reads until the receive FIFO overflows (the run stops at the
        # first interface failure): sixteen operations, eight repeats — 128 reads of one frame over the three known
        # frames in turn, or 128 reads of all three in one read. How far a run gets is what it is to find out.
        for name, ops in (("rate1", [(0xB98 + k % 3, 1) for k in range(16)]), ("rate3", [(0xB98, 3)] * 16)):
            pr = [0] * 32
            pr[0:10] = [0x31504D53, 1, 2, 0xB98, 0xB9A, 0xB99, 16, 8, 4, 0x00200000]
            for k, (far, n) in enumerate(ops):
                pr[16 + k] = far
                pr[10 + k // 8] |= n << (4 * (k % 8))
            er = {k: v for k, v in expected.items() if k not in ("records", "result_words", "console")}
            er.update(stage=name, params=[f"{w:08x}" for w in pr])
            (BUILD / f"expected_{name}.json").write_text(json.dumps(er, indent=1) + "\n")
        # the same count for the pair of reads the walk makes at each frame: the pad alone, then the frame, at one address
        # (stage 3). Eight pairs over the three known frames, eight repeats: 64 pairs in a run.
        pp = [0] * 32
        pp[0:10] = [0x31504D53, 1, 3, 0xB98, 0xB9A, 0xB99, 16, 8, 24, 0x00200000]
        for k in range(16):
            pp[16 + k] = 0xB98 + (k // 2) % 3
            pp[10 + k // 8] |= (k % 2) << (4 * (k % 8))             # even places: the pad alone (0); odd places: one frame
        ep = {k: v for k, v in expected.items() if k not in ("records", "result_words", "console")}
        ep.update(stage="ratep", params=[f"{w:08x}" for w in pp])
        (BUILD / "expected_ratep.json").write_text(json.dumps(ep, indent=1) + "\n")
        # and the same pairs at 0xb80..0xb87, the first eight addresses of the walk
        pw = list(pp)
        pw[3] = 0xB80
        for k in range(16):
            pw[16 + k] = 0xB80 + k // 2
        ew = dict(ep, stage="ratew", params=[f"{w:08x}" for w in pw])
        (BUILD / "expected_ratew.json").write_text(json.dumps(ew, indent=1) + "\n")
        pf = list(pw); pf[7] = 1                                    # one repeat: each frame read once
        (BUILD / "expected_ratef.json").write_text(json.dumps(dict(ew, stage="ratef", params=[f"{w:08x}" for w in pf]), indent=1) + "\n")
        # diagnostics (docs/s1b_plan.md, section 17). dxw*: the walk, kept to the 26 addresses it has already read
        # (envelope 0xb80..0xb99), with more stack beneath its reads. dxs*: stage 5 — the reads of the walk's first pass,
        # the pad alone then the frame at each of those 26 addresses, made by the stage-3 loop — with more stack likewise.
        # A trailing n or r (section 20): the same set with the loop that waits for a transfer changed, and nothing else —
        # n: nothing stored until the transfer is over; r: nothing stored and nothing loaded. Made for the two sets whose
        # reads lay where the overflows fell: the walk as it was, and stage 5 at the depth of the walk's reference reads.
        for extra, poll, name in ((0, 0, "dxw0"), (6, 0, "dxw6"), (8, 0, "dxw8"), (0, 1, "dxw0n"), (0, 2, "dxw0r")):
            pd = list(p4); pd[4] = 0xB99; pd[15] = extra | poll << 8
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(e4, stage=name, params=[f"{w:08x}" for w in pd]), indent=1) + "\n")
        for extra, poll, name in ((0, 0, "dxs0"), (10, 0, "dxs10"), (18, 0, "dxs18"), (10, 1, "dxs10n"), (10, 2, "dxs10r")):
            ps = [0] * 32
            ps[0:10] = [0x31504D53, 1, 5, 0xB80, 0xB99, 0xB99, 1, 1, 24, 0x00200000]
            ps[14], ps[15], ps[16] = 26, extra | poll << 8, 0xB80
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(e4, stage=name, params=[f"{w:08x}" for w in ps]), indent=1) + "\n")
        # S2.0 (docs/s2_plan.md, section 6): the table-driven stage with the register read after each operation chosen
        # by the host. The carrier loaded, the three known frames the envelope. Four operations, each three times: the
        # reference frame and then the FAR register (the control: the rule of S1b.0); and, with no frame read at all,
        # one word of IDCODE, of CTL0 and of STAT. The wait that touches no memory. No anomaly is budgeted for.
        p20 = [0] * 32
        p20[0:10] = [0x31504D53, 1, 6, 0xB98, 0xB9A, 0xB99, 4, 3, 0, 0x00200000]
        p20[10] = 1 | 15 << 4 | 15 << 8 | 15 << 12                 # one frame; then three times no read
        p20[12] = 0 | 1 << 4 | 2 << 8 | 3 << 12                    # FAR, IDCODE, CTL0, STAT
        p20[15] = 2 << 8
        p20[16:20] = [0xB99] * 4
        rec20 = 1 + 4 * 3 + 1
        (BUILD / "expected_s2_0.json").write_text(json.dumps(dict(
            e4, stage="S2.0, three more registers read through PCAP", params=[f"{w:08x}" for w in p20], records=rec20, result_words=64 + rec20 * 480,
            frames=expected["frames"],
            console=["SM6 start", "SM6 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec20, 64 + rec20 * 480)]), indent=1) + "\n")
        # S2.1 (section 7): the same stage with user logic between the reference frame's first reading and the register
        # reads. The design is s2a, not the carrier: what is loaded is taken from the record its build wrote, and no
        # frame has a known content. The second envelope is the design's eight registers; the four SLCR words are the
        # ones recorded on this board on 2026-11-13 (evidence/ret2uboot_17A6_2026-11-13/RESULT.md).
        design = json.loads((ROOT / "pl" / "s2a" / "design.json").read_text())
        built = json.loads((ROOT / "pl" / "s2a" / "build.json").read_text())
        p21 = [0] * 32
        p21[0:10] = [0x31504D53, 1, 7, 0xB98, 0xB9A, 0xB99, 3, 3, 0, 0x00200000]
        p21[10] = 15 | 15 << 4 | 15 << 8
        p21[12] = 1 | 2 << 4 | 3 << 8                              # IDCODE, CTL0, STAT
        p21[15] = 2 << 8
        p21[16:19] = [0xB99] * 3
        p21[24], p21[25], p21[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
        p21[28:32] = [0x0000000F, 0x00000000, 0x00400800, 0x0000003F]
        rec21, plb = 1 + 3 * 3 + 1, 16 + 2 * 1280
        e21 = {k: v for k, v in e4.items() if k != "pl_design"}
        (BUILD / "expected_s2_1.json").write_text(json.dumps(dict(
            e21, stage="S2.1, the path to user logic and the design from its own side", params=[f"{w:08x}" for w in p21],
            pl_design={"sha256": built["bitstream"]["sha256"], "bytes": built["bitstream"]["bytes"], "file": "build/pl/s2a.bit", "card_name": "s2a.bit",
                       "note": "the probe design s2a (pl/s2a), built here and loaded as an opaque file"},
            records=rec21, result_words=64 + plb + rec21 * 480,
            console=["SM7 start", "SM7 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec21, 64 + plb + rec21 * 480)]), indent=1) + "\n")
        # S3.0 (docs/s3_plan.md, section 5): the sets of S2.0 and S2.1, each with one operation more — one word of COR0,
        # with no frame read — and nothing else changed. s3_0: the carrier, five operations, each three times. s3_0b: s2a.
        p30 = list(p20)
        p30[6] = 5
        p30[10] |= 15 << 16
        p30[12] |= 4 << 16                                         # FAR, IDCODE, CTL0, STAT, COR0
        p30[20] = 0xB99
        rec30 = 1 + 5 * 3 + 1
        (BUILD / "expected_s3_0.json").write_text(json.dumps(dict(
            e4, stage="S3.0, COR0 read through PCAP, the carrier loaded", params=[f"{w:08x}" for w in p30], records=rec30, result_words=64 + rec30 * 480,
            frames=expected["frames"],
            console=["SM6 start", "SM6 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec30, 64 + rec30 * 480)]), indent=1) + "\n")
        p30b = list(p21)
        p30b[6] = 4
        p30b[10] |= 15 << 12
        p30b[12] |= 4 << 12                                        # IDCODE, CTL0, STAT, COR0
        p30b[19] = 0xB99
        rec30b = 1 + 4 * 3 + 1
        (BUILD / "expected_s3_0b.json").write_text(json.dumps(dict(
            e21, stage="S3.0, COR0 read through PCAP, the design s2a loaded", params=[f"{w:08x}" for w in p30b],
            pl_design={"sha256": built["bitstream"]["sha256"], "bytes": built["bitstream"]["bytes"], "file": "build/pl/s2a.bit", "card_name": "s2a.bit",
                       "note": "the probe design s2a (pl/s2a), built here and loaded as an opaque file"},
            records=rec30b, result_words=64 + plb + rec30b * 480,
            console=["SM7 start", "SM7 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec30b, 64 + plb + rec30b * 480)]), indent=1) + "\n")
        # S2.2 (section 19): stage 8 — the gates and the second envelope of S2.1; block type 0 whole, as the census has
        # it, as the envelope; three states of the design's RAM: all zero, all one, all zero. The set has no list of
        # reads: a run is of one share of the census's addresses, which the run script adds (s1a_run.with_share), and
        # with it the number of records and what the console must show.
        census = json.loads((ROOT / "census" / "frame_census_17A6.json").read_text())
        block0 = [int(e["far"], 16) for e in census["entries"] if e["block_type"] == 0]
        p22 = [0] * 32
        p22[0:10] = [0x31504D53, 1, 8, min(block0), max(block0), 0xB99, 0, 3, 0, 0x00200000]
        p22[15] = 2 << 8
        p22[17] = 0x010                                             # all zero, all one, all zero
        p22[24], p22[25], p22[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
        p22[28:32] = [0x0000000F, 0x00000000, 0x00400800, 0x0000003F]
        e22 = {k: v for k, v in e21.items() if k not in ("frames", "records", "result_words", "console")}
        (BUILD / "expected_s2_2.json").write_text(json.dumps(dict(
            e22, stage="S2.2, the RAM in readback: block type 0 in three states, a share a run", params=[f"{w:08x}" for w in p22],
            pl_design={"sha256": built["bitstream"]["sha256"], "bytes": built["bitstream"]["bytes"], "file": "build/pl/s2a.bit", "card_name": "s2a.bit",
                       "note": "the probe design s2a (pl/s2a), built here and loaded as an opaque file"}), indent=1) + "\n")
        # S2.3 (section 29): stage 9 — the gates, the envelopes and the reference frame of S2.2. The two sets, the code
        # run's and the singles', are alike here: neither has states, reads or accesses of its own. How many states,
        # how many reads, how many entries the list of accesses has and which registers it writes are four words the
        # run script fills in with the plan of the run (s1a_run.with_plan), and with them the lists themselves.
        p23 = [0] * 32
        p23[0:10] = [0x31504D53, 1, 9, min(block0), max(block0), 0xB99, 0, 0, 0, 0x00200000]
        p23[15] = 2 << 8
        p23[24], p23[25], p23[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
        p23[28:32] = [0x0000000F, 0x00000000, 0x00400800, 0x0000003F]
        for name, what in (("s2_3c", "the code run: eighteen states over the column of S2.2's candidates"),
                           ("s2_3s", "a run of the singles: sixty-six states over the reads that deliver the frames with candidates")):
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e22, stage=f"S2.3, which bit is which cell — {what}", params=[f"{w:08x}" for w in p23],
                pl_design={"sha256": built["bitstream"]["sha256"], "bytes": built["bitstream"]["bytes"], "file": "build/pl/s2a.bit", "card_name": "s2a.bit",
                           "note": "the probe design s2a (pl/s2a), built here and loaded as an opaque file"}), indent=1) + "\n")
        # S2.4 (sections 37 and 38): the same stage and the same image. A set of S2.4 is the set of S2.3 word for word —
        # what parts them, the word that allows the shift, is among the four the run script fills in with the plan.
        for name, what in (("s2_4f", "part 1: one share of block type 0 in three states of the shift registers"),
                           ("s2_4c", "part 2, the code run: seventeen states over the column of part 1's candidates"),
                           ("s2_4s", "part 2, a run of the singles: sixty-six states over the reads that deliver the frames with candidates"),
                           ("s2_4p", "part 2, the pairs: six states over the same reads, for bit 5 of the status")):
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e22, stage=f"S2.4, the shift registers — {what}", params=[f"{w:08x}" for w in p23],
                pl_design={"sha256": built["bitstream"]["sha256"], "bytes": built["bitstream"]["bytes"], "file": "build/pl/s2a.bit", "card_name": "s2a.bit",
                           "note": "the probe design s2a (pl/s2a), built here and loaded as an opaque file"}), indent=1) + "\n")
        # The run of the fours (docs/s4_plan.md, sections 45 and 46): the set of S2.3 word for word, once more — stage 9,
        # s2a, no write of configuration memory. Its forty states and both lists are filled in with the plan of the run.
        (BUILD / "expected_s4_b5.json").write_text(json.dumps(dict(
            e22, stage="The run of the fours: where bit 5 of the status shows — forty states of the RAM over the reads that deliver its frames", params=[f"{w:08x}" for w in p23],
            pl_design={"sha256": built["bitstream"]["sha256"], "bytes": built["bitstream"]["bytes"], "file": "build/pl/s2a.bit", "card_name": "s2a.bit",
                       "note": "the probe design s2a (pl/s2a), built here and loaded as an opaque file"}), indent=1) + "\n")
        # S2.5 (sections 45 and 46): the same stage and the same image with the second probe design, s2b — another file,
        # another hash, another identification word, and its name on the card.
        design_b = json.loads((ROOT / "pl" / "s2b" / "design.json").read_text())
        built_b = json.loads((ROOT / "pl" / "s2b" / "build.json").read_text())
        p25 = list(p23)
        p25[26] = int(design_b["id"], 16)
        for name, what in (("s2_5f", "part 1: one share of block type 0 as loaded, all one, all zero"),
                           ("s2_5c", "part 2, the code run: eighteen states over the reads that deliver the frames with candidates"),
                           ("s2_5s", "part 2, a run of the singles: eighteen states over the same reads")):
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e22, stage=f"S2.5, other sites — {what}", params=[f"{w:08x}" for w in p25],
                pl_design={"sha256": built_b["bitstream"]["sha256"], "bytes": built_b["bitstream"]["bytes"], "file": "build/pl/s2b.bit", "card_name": "s2b.bit",
                           "note": "the probe design s2b (pl/s2b), built here and loaded as an opaque file"}), indent=1) + "\n")
        # S5.1 to S5.3 (docs/s5_plan.md, section 11): the same stage and image with the family s5a, a set for each member.
        # What differs between two of them is the file that is loaded, and nothing else.
        design_5 = json.loads((ROOT / "pl" / "s5a" / "design.json").read_text())
        built_5 = json.loads((ROOT / "pl" / "s5a" / "build.json").read_text())
        p5 = list(p23)
        p5[26] = int(design_5["id"], 16)
        for member, its in built_5["members"].items():
            (BUILD / f"expected_s5_{member}.json").write_text(json.dumps(dict(
                e22, stage=f"S5, ordinary LUTs — the member {member} of the family s5a", params=[f"{w:08x}" for w in p5],
                pl_design={"sha256": its["sha256"], "bytes": its["bytes"], "file": f"build/pl/{its['file']}", "card_name": its["file"],
                           "note": f"the probe design s5a (pl/s5a) with the contents of the member {member}, built here and loaded as an opaque file"}), indent=1) + "\n")
        # BRAM (docs/bram_plan.md, section 11): the same stage and image with the design bram_a, a set for each run of
        # each step. All are one in every word but the name of the step: which run a set is, is the plan's to say.
        # BRAM.1 has its sets twice: as it was first planned (bram_1_*, of which one run is stored) and as it is run
        # since (bram_1b_*: section 16).
        # The envelope of addresses goes on to the last of block type 1 in the census; the reference frame stays
        # where it was, in block type 0, which no state of this design moves.
        import bram_states
        design_g = json.loads((ROOT / "pl" / "bram_a" / "design.json").read_text())
        built_g = json.loads((ROOT / "pl" / "bram_a" / "build.json").read_text())
        pg = list(p23)
        pg[4] = max(int(e["far"], 16) for e in census["entries"] if e["block_type"] == bram_states.BLOCK_TYPE)
        pg[26] = int(design_g["id"], 16)
        for name, (step, index) in bram_states.SETS.items():
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e22, stage=f"BRAM.{bram_states.NAME[step]}, block RAM — run {index}, under the design bram_a", params=[f"{w:08x}" for w in pg],
                pl_design={"sha256": built_g["bitstream"]["sha256"], "bytes": built_g["bitstream"]["bytes"], "file": "build/pl/bram_a.bit", "card_name": "bram_a.bit",
                           "note": "the probe design bram_a (pl/bram_a), built here and loaded as an opaque file"}), indent=1) + "\n")
        # BRAM.6 to BRAM.10 (docs/bram_plan.md, sections 23 to 25): the same again with the design bram_b.
        import bramb_states
        design_h = json.loads((ROOT / "pl" / "bram_b" / "design.json").read_text())
        built_h = json.loads((ROOT / "pl" / "bram_b" / "build.json").read_text())
        ph = list(pg)
        ph[26] = int(design_h["id"], 16)
        for name, (step, index) in bramb_states.SETS.items():
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e22, stage=f"BRAM.{bramb_states.NAME[step]}, block RAM — run {index}, under the design bram_b", params=[f"{w:08x}" for w in ph],
                pl_design={"sha256": built_h["bitstream"]["sha256"], "bytes": built_h["bitstream"]["bytes"], "file": "build/pl/bram_b.bit", "card_name": "bram_b.bit",
                           "note": "the probe design bram_b (pl/bram_b), built here and loaded as an opaque file"}), indent=1) + "\n")
        # S3.1 (docs/s3_plan.md, section 17): the third probe design, s3a, and the image as it is. s3_1r: the set of s3_0
        # word for word — stage 6, the five operations three times — with s3a loaded and no known frame; what the run
        # script must read at the prompt before `go` (the four SLCR words, the design's identification) is said beside
        # the parameter block, which has no place for it in this stage.
        design_3 = json.loads((ROOT / "pl" / "s3a" / "design.json").read_text())
        built_3 = json.loads((ROOT / "pl" / "s3a" / "build.json").read_text())
        pl_3 = {"sha256": built_3["bitstream"]["sha256"], "bytes": built_3["bitstream"]["bytes"], "file": "build/pl/s3a.bit", "card_name": "s3a.bit",
                "note": "the probe design s3a (pl/s3a), built here and loaded as an opaque file"}
        slcr = [0x0000000F, 0x00000000, 0x00400800, 0x0000003F]
        (BUILD / "expected_s3_1r.json").write_text(json.dumps(dict(
            e21, stage="S3.1, run 1: the configuration registers read through PCAP, the design s3a loaded", params=[f"{w:08x}" for w in p30],
            pl_design=pl_3, at_the_prompt={"slcr": [f"{w:08x}" for w in slcr], "id": f"{int(design_3['id'], 16):08x}", "address": f"{PL_BASE:08x}"},
            records=rec30, result_words=64 + rec30 * 480,
            console=["SM6 start", "SM6 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec30, 64 + rec30 * 480)]), indent=1) + "\n")
        # s3_1c: the capture run — stage 9 with the envelope of the register sets (the three known addresses) and the
        # reference frame as its one read. Five states; both lists are made by host/s3_1_states.py from the design's
        # record and written here with the set: nothing of this run is planned at run time.
        import s3_1_states
        import s2_2_shares
        plan_3 = s3_1_states.plan(design_3, 0xB99)
        p31 = [0] * 32
        p31[0:10] = [0x31504D53, 1, 9, 0xB98, 0xB9A, 0xB99, 0, len(plan_3["states"]), 0, 0x00200000]
        p31[15] = 2 << 8
        p31[16], p31[18], p31[19] = len(plan_3["reads"]), len(plan_3["entries"]), plan_3["may_write"]
        p31[24], p31[25], p31[26] = PL_BASE, PL_BASE + 0x1F, int(design_3["id"], 16)
        p31[28:32] = slcr
        rec31 = 4 + len(plan_3["states"]) * len(plan_3["reads"])
        (BUILD / "expected_s3_1c.json").write_text(json.dumps(dict(
            e22, stage="S3.1, run 2: the design s3a from its own side and four captures, the reference frame read after each", params=[f"{w:08x}" for w in p31],
            pl_design=pl_3, list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_3["reads"])], acc=[f"{w:08x}" for w in plan_3["acc"]],
            records=rec31, result_words=plan_3["hdr"] + rec31 * 480,
            console=["SM9 start", "SM9 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (rec31, plan_3["hdr"] + rec31 * 480)]), indent=1) + "\n")
        # S3.2 (docs/s3_plan.md, section 26): stage 9 over block type 0 with the design s3a — the set of S2.5, part 1,
        # word for word but for the design. Both lists and the words that count them are the plan's, made at run time.
        p32 = list(p23)
        p32[26] = int(design_3["id"], 16)
        (BUILD / "expected_s3_2.json").write_text(json.dumps(dict(
            e22, stage="S3.2: one share of block type 0 as loaded and after six captures — all zero, all one, all zero, each twice",
            params=[f"{w:08x}" for w in p32], pl_design=pl_3), indent=1) + "\n")
        # S3.3 (docs/s3_plan.md, section 33): the one run that tells the probes apart — the set of S3.2 word for word.
        # Both lists and the words that count them are the plan's, made at run time from what S3.2 found.
        (BUILD / "expected_s3_3.json").write_text(json.dumps(dict(
            e22, stage="S3.3: the frames in which S3.2 found its places, as loaded and after 52 captures — every word of the probes twice",
            params=[f"{w:08x}" for w in p32], pl_design=pl_3), indent=1) + "\n")
        # S3.4 (docs/s3_plan.md, sections 41 to 45): the fourth probe design, s3b, and the image as it is — the set of
        # S3.2 word for word but for the design, for both parts. Both lists and the words that count them are the
        # plan's, made at run time: part 1's from the census, part 2's from what part 1 finds.
        design_3b = json.loads((ROOT / "pl" / "s3b" / "design.json").read_text())
        built_3b = json.loads((ROOT / "pl" / "s3b" / "build.json").read_text())
        pl_3b = {"sha256": built_3b["bitstream"]["sha256"], "bytes": built_3b["bitstream"]["bytes"], "file": "build/pl/s3b.bit", "card_name": "s3b.bit",
                 "note": "the probe design s3b (pl/s3b), built here and loaded as an opaque file"}
        p34 = list(p23)
        p34[26] = int(design_3b["id"], 16)
        for name, what in (("s3_4f", "S3.4, part 1: one share of block type 0 as loaded and after six captures — every probe zero, one, zero, each twice"),
                           ("s3_4w", "S3.4, part 2: reads of the frames in which part 1 found its places, as loaded and after 70 captures — every word of the probes twice")):
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e22, stage=what, params=[f"{w:08x}" for w in p34], pl_design=pl_3b), indent=1) + "\n")
        # S4.0 and S4.1 (docs/s4_plan.md, sections 14 and 15): stage 10, the design s2a, the image that can write. All
        # three lists of a run are made by host/s4_1_states.py — from the design's record, the census and what S2.3 and
        # S2.4 stored — and written here with the set: nothing of these runs is planned at run time. The words a write
        # is held to: IDCODE without its four highest bits and CTL0, as S3.0 read them under this design (its stored
        # verdict); COR1 has none here — nothing has read it — and the run script fills in what S4.0 read, when that is
        # stored (s1a_run.with_cor1). s4_0 makes no write and is held to none of the three.
        import s1a_run
        import s4_1_states
        under = s1a_run.registers_read(json.loads(s1a_run.REGISTERS_UNDER_S2A.read_text()), ("IDCODE", "CTL0"), s1a_run.REGISTERS_UNDER_S2A)
        census = json.loads(s2_2_shares.CENSUS.read_text())
        maps = [json.loads(f.read_text()) for f in (s4_1_states.RAM_MAP, s4_1_states.SRL_MAP)]
        pl_2a = {"sha256": built["bitstream"]["sha256"], "bytes": built["bitstream"]["bytes"], "file": "build/pl/s2a.bit", "card_name": "s2a.bit",
                 "note": "the probe design s2a (pl/s2a), built here and loaded as an opaque file"}
        for name, kind, what in (("s4_0", s4_1_states.NONE, "S4.0: the image that can write, run with no write — S2.3's first state over the column of the RAM, and COR1 read"),
                                 ("s4_1a", s4_1_states.LOADED, "S4.1, the RAM as loaded: one frame of the RAM sent back as read, the frame after it with it"),
                                 # s4_1b's words say what the run was meant to be. It was not that: the frame it wrote held no cell its state
                                 # set (docs/s4_plan.md, section 20). The set is left as the run was given it; s4_1c is the run it was meant to be.
                                 ("s4_1b", s4_1_states.SET, "S4.1, the RAM set by user logic first: the same write of a frame that is not the frame loaded"),
                                 ("s4_1c", s4_1_states.ONES, "S4.1, every cell of the RAM set to one by user logic first: the same write, of a frame all of whose cells of the RAM are set"),
                                 ("s4_2a", s4_1_states.UP, "S4.2, the RAM as loaded: one bit of the frame written turned over by a write — a cell that holds zero — and turned back by a second"),
                                 ("s4_2b", s4_1_states.DOWN, "S4.2, every cell of the RAM set to one by user logic first: one bit of the frame written turned over by a write — a cell that holds one — and turned back by a second")):
            plan_4 = s4_1_states.plan(kind, design, census, *maps)
            p40 = [0] * 32
            p40[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_4["states"]), 0, 0x00200000]
            p40[15] = 2 << 8
            p40[16], p40[18], p40[19] = len(plan_4["reads"]), len(plan_4["entries"]), plan_4["may_write"]
            p40[20], p40[21], p40[22] = plan_4["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
            p40[24], p40[25], p40[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
            p40[28:32] = slcr
            (BUILD / f"expected_{name}.json").write_text(json.dumps(dict(
                e22, stage=what, params=[f"{w:08x}" for w in p40], pl_design=pl_2a,
                list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_4["reads"])], acc=[f"{w:08x}" for w in plan_4["acc"]],
                wblk=[f"{w:08x}" for w in plan_4["wblk"]], records=plan_4["records"], result_words=plan_4["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_4["records"], plan_4["result_words"])]),
                indent=1) + "\n")
        # S4.3 (docs/s4_plan.md, sections 31 and 32): the sixteen sets, written whole as S4.1's and S4.2's are — the
        # block of parameters as theirs, the three lists from host/s4_3_states.py for that run of that part.
        import s4_3_states
        for kind, before in ((s4_3_states.UP, "the RAM as loaded"), (s4_3_states.DOWN, "every cell of the RAM set to one by user logic first")):
            for run in s4_3_states.runs(census, maps[0]):
                plan_43 = s4_3_states.plan(kind, run["run"], design, census, *maps)
                p43 = [0] * 32
                p43[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_43["states"]), 0, 0x00200000]
                p43[15] = 2 << 8
                p43[16], p43[18], p43[19] = len(plan_43["reads"]), len(plan_43["entries"]), plan_43["may_write"]
                p43[20], p43[21], p43[22] = plan_43["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
                p43[24], p43[25], p43[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
                p43[28:32] = slcr
                (BUILD / f"expected_{s4_3_states.set_name(kind, run['run'])}.json").write_text(json.dumps(dict(
                    e22, stage=f"S4.3, {before}, run {run['run']}: every cell of word {run['word']} of the frame at {run['address']:#010x} turned over "
                               "by a write and turned back by a second, one after the other",
                    params=[f"{w:08x}" for w in p43], pl_design=pl_2a,
                    list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_43["reads"])], acc=[f"{w:08x}" for w in plan_43["acc"]],
                    wblk=[f"{w:08x}" for w in plan_43["wblk"]], records=plan_43["records"], result_words=plan_43["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_43["records"], plan_43["result_words"])]),
                    indent=1) + "\n")
        # S4.4a and S4.4b (docs/s4_plan.md, sections 49 and 50): the eight sets of the pass and the set of the four,
        # written whole as S4.3's are — the three lists from host/s4_4_states.py for that run of that part.
        import s4_4_states
        found = json.loads(s4_4_states.FOUND.read_text())
        runs_44 = s4_4_states.plan(s4_4_states.PASS, 0, design, census, *maps, found)["runs"]
        for kind, runs in ((s4_4_states.PASS, runs_44), (s4_4_states.FOUR, 1)):
            for run in range(runs):
                plan_44 = s4_4_states.plan(kind, run, design, census, *maps, found)
                cells = ", ".join(f"cell {c['cell']} at {c['address']:#010x}/{c['word']}/{c['bit']}" for c in plan_44["cells"])
                p44 = [0] * 32
                p44[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_44["states"]), 0, 0x00200000]
                p44[15] = 2 << 8
                p44[16], p44[18], p44[19] = len(plan_44["reads"]), len(plan_44["entries"]), plan_44["may_write"]
                p44[20], p44[21], p44[22] = plan_44["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
                p44[24], p44[25], p44[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
                p44[28:32] = slcr
                (BUILD / f"expected_{s4_4_states.set_name(kind, run)}.json").write_text(json.dumps(dict(
                    e22, stage=(f"S4.4a, the pass, run {run} of {runs}: {cells} turned over by writes and turned back, and the reads "
                                f"{plan_44['reads'][0][0]:#010x} to {plan_44['reads'][-1][0] + plan_44['reads'][-1][1] - 1:#010x} of block type 0 before, with "
                                "both standing, and after" if kind == s4_4_states.PASS else
                                f"S4.4b, the four: {cells} turned over by a write each, one after the other, and turned back in the opposite order"),
                    params=[f"{w:08x}" for w in p44], pl_design=pl_2a,
                    list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_44["reads"])], acc=[f"{w:08x}" for w in plan_44["acc"]],
                    wblk=[f"{w:08x}" for w in plan_44["wblk"]], records=plan_44["records"], result_words=plan_44["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_44["records"], plan_44["result_words"])]),
                    indent=1) + "\n")
        # S4.4c and S4.4d (docs/s4_plan.md, sections 49 and 50): four sets each, written whole as the others of S4.4
        # are — the three lists from host/s4_4c_states.py for that run of that part.
        import s4_4c_states
        for kind in s4_4c_states.KINDS:
            for run in range(1, s4_4c_states.RUNS + 1):
                plan_4c = s4_4c_states.plan(kind, run, design, census, *maps)
                at = plan_4c["place"]
                where = f"the place {at['address']:#010x}/{at['word']}/{at['bit']} of the shift registers ({at['rule']}; register {at['register']}, output {at['output']})"
                p4c = [0] * 32
                p4c[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_4c["states"]), 0, 0x00200000]
                p4c[15] = 2 << 8
                p4c[16], p4c[18], p4c[19] = len(plan_4c["reads"]), len(plan_4c["entries"]), plan_4c["may_write"]
                p4c[20], p4c[21], p4c[22] = plan_4c["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
                p4c[24], p4c[25], p4c[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
                p4c[28:32] = slcr
                (BUILD / f"expected_{s4_4c_states.set_name(kind, run)}.json").write_text(json.dumps(dict(
                    e22, stage=(f"S4.4c, run {run}: 32 zeros shifted in, {where} turned over by a write, and turned back by a second" if kind == s4_4c_states.PLACE else
                                f"S4.4d, run {run}: 32 zeros shifted in, {where} turned over by a write, then one shift, then 32"),
                    params=[f"{w:08x}" for w in p4c], pl_design=pl_2a,
                    list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_4c["reads"])], acc=[f"{w:08x}" for w in plan_4c["acc"]],
                    wblk=[f"{w:08x}" for w in plan_4c["wblk"]], records=plan_4c["records"], result_words=plan_4c["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_4c["records"], plan_4c["result_words"])]),
                    indent=1) + "\n")
        # S4.4e, round 1 (docs/s4_plan.md, sections 63 and 64): four sets a part, written whole as the others of S4.4
        # are — the three lists from host/s4_4e_states.py for that run of that part.
        import s4_4e_states
        for part in s4_4e_states.PARTS:
            for run in s4_4e_states.runs(census, maps[1]):
                plan_4e = s4_4e_states.plan(part, run["run"], design, census, *maps)
                p4e = [0] * 32
                p4e[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_4e["states"]), 0, 0x00200000]
                p4e[15] = 2 << 8
                p4e[16], p4e[18], p4e[19] = len(plan_4e["reads"]), len(plan_4e["entries"]), plan_4e["may_write"]
                p4e[20], p4e[21], p4e[22] = plan_4e["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
                p4e[24], p4e[25], p4e[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
                p4e[28:32] = slcr
                (BUILD / f"expected_{s4_4e_states.set_name(part, run['run'])}.json").write_text(json.dumps(dict(
                    e22, stage=f"S4.4e, round 1, run {run['run']} with the registers all {part}: 32 shifts, then the {len(plan_4e['places'])} places of word "
                               f"{plan_4e['write']['word']} of {plan_4e['write']['address']:#010x} that the rule takes, each turned over by a write and turned "
                               "back by a second",
                    params=[f"{w:08x}" for w in p4e], pl_design=pl_2a,
                    list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_4e["reads"])], acc=[f"{w:08x}" for w in plan_4e["acc"]],
                    wblk=[f"{w:08x}" for w in plan_4e["wblk"]], records=plan_4e["records"], result_words=plan_4e["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_4e["records"], plan_4e["result_words"])]),
                    indent=1) + "\n")
        # S4.4e, round 2 (docs/s4_plan.md, sections 63 and 69): six sets, the registers all zero, written whole — the
        # three lists from host/s4_4e2_states.py for that run; the write block of each is of the second form.
        import s4_4e2_states
        for part in s4_4e2_states.PARTS:
            for run in s4_4e2_states.runs(census, maps[1]):
                plan_e2 = s4_4e2_states.plan(part, run["run"], design, census, *maps)
                pe2 = [0] * 32
                pe2[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_e2["states"]), 0, 0x00200000]
                pe2[15] = 2 << 8
                pe2[16], pe2[18], pe2[19] = len(plan_e2["reads"]), len(plan_e2["entries"]), plan_e2["may_write"]
                pe2[20], pe2[21], pe2[22] = plan_e2["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
                pe2[24], pe2[25], pe2[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
                pe2[28:32] = slcr
                what = "that read as they are and that round 1 left out" if run["kind"] == s4_4e2_states.LEFT_OUT else "that read an output inverted"
                (BUILD / f"expected_{s4_4e_states.set_name(part, run['run'])}.json").write_text(json.dumps(dict(
                    e22, stage=f"S4.4e, round 2, run {run['run']} with the registers all {part}: 32 shifts, then the {len(plan_e2['places'])} places of word "
                               f"{plan_e2['write']['word']} of {plan_e2['write']['address']:#010x} {what}, each turned over by a write and by a second, "
                               "each write naming the bits of its two frames that reading C is not held in",
                    params=[f"{w:08x}" for w in pe2], pl_design=pl_2a,
                    list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_e2["reads"])], acc=[f"{w:08x}" for w in plan_e2["acc"]],
                    wblk=[f"{w:08x}" for w in plan_e2["wblk"]], records=plan_e2["records"], result_words=plan_e2["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_e2["records"], plan_e2["result_words"])]),
                    indent=1) + "\n")
        # S4.4e, round 2, the part on the second frame (docs/s4_plan.md, sections 68 and 69): one set, written whole —
        # the three lists from host/s4_4es_states.py; its write block is of the second form.
        import s4_4es_states
        plan_es = s4_4es_states.plan(design, census, *maps)
        pes = [0] * 32
        pes[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_es["states"]), 0, 0x00200000]
        pes[15] = 2 << 8
        pes[16], pes[18], pes[19] = len(plan_es["reads"]), len(plan_es["entries"]), plan_es["may_write"]
        pes[20], pes[21], pes[22] = plan_es["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
        pes[24], pes[25], pes[26] = PL_BASE, PL_BASE + 0x1F, int(design["id"], 16)
        pes[28:32] = slcr
        at_es = plan_es["write"]
        (BUILD / f"expected_{s4_4es_states.SET}.json").write_text(json.dumps(dict(
            e22, stage=f"S4.4e, round 2, the second frame: the RAM as loaded; two streams at {at_es['first']:#010x} whose second frame, {at_es['after']:#010x}, has "
                       f"word {at_es['cell']['word']} bit {at_es['cell']['bit']} (cell {at_es['cell']['cell']}) turned over; then the same bit turned over and back "
                       f"by two streams at {at_es['after']:#010x}",
            params=[f"{w:08x}" for w in pes], pl_design=pl_2a,
            list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_es["reads"])], acc=[f"{w:08x}" for w in plan_es["acc"]],
            wblk=[f"{w:08x}" for w in plan_es["wblk"]], records=plan_es["records"], result_words=plan_es["result_words"],
            console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_es["records"], plan_es["result_words"])]),
            indent=1) + "\n")
        # S5.5 (docs/s5_plan.md, sections 6 and 16): three sets, stage 10 under s2b, written whole as those of S4 are — the
        # three lists from host/s5_5_states.py for that run.
        import s5_5_states
        map_b = json.loads(s5_5_states.RAM_MAP.read_text())
        for run in range(s5_5_states.RUNS):
            plan_55 = s5_5_states.plan(run, design_b, census, map_b)
            p55 = [0] * 32
            p55[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_55["states"]), 0, 0x00200000]
            p55[15] = 2 << 8
            p55[16], p55[18], p55[19] = len(plan_55["reads"]), len(plan_55["entries"]), plan_55["may_write"]
            p55[20], p55[21], p55[22] = plan_55["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
            p55[24], p55[25], p55[26] = PL_BASE, PL_BASE + 0x1F, int(design_b["id"], 16)
            p55[28:32] = slcr
            sites = ", ".join(dict.fromkeys(c["name"] for c in plan_55["cells"]))
            (BUILD / f"expected_{s5_5_states.set_name(run)}.json").write_text(json.dumps(dict(
                e22, stage=f"S5.5, run {run}: under s2b as loaded, one cell of each memory of {sites} turned over by a write and turned back by a second",
                params=[f"{w:08x}" for w in p55],
                pl_design={"sha256": built_b["bitstream"]["sha256"], "bytes": built_b["bitstream"]["bytes"], "file": "build/pl/s2b.bit", "card_name": "s2b.bit",
                           "note": "the probe design s2b (pl/s2b), built here and loaded as an opaque file"},
                list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_55["reads"])], acc=[f"{w:08x}" for w in plan_55["acc"]],
                wblk=[f"{w:08x}" for w in plan_55["wblk"]], records=plan_55["records"], result_words=plan_55["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_55["records"], plan_55["result_words"])]),
                indent=1) + "\n")
        # S5.4 (docs/s5_plan.md, sections 5 and 19): fourteen sets, stage 10 under the member w16 of s5a — the three lists from
        # host/s5_4_states.py for that run.
        import s5_4_states
        table_5 = json.loads(s5_4_states.TABLE.read_text())
        member = built_5["members"][s5_4_states.MEMBER]
        for run in range(s5_4_states.RUNS):
            plan_54 = s5_4_states.plan(run, design_5, census, table_5)
            p54 = [0] * 32
            p54[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_54["states"]), 0, 0x00200000]
            p54[15] = 2 << 8
            p54[16], p54[18], p54[19] = len(plan_54["reads"]), len(plan_54["entries"]), plan_54["may_write"]
            p54[20], p54[21], p54[22] = plan_54["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
            p54[24], p54[25], p54[26] = PL_BASE, PL_BASE + 0x1F, int(design_5["id"], 16)
            p54[28:32] = slcr
            sites = ", ".join(dict.fromkeys(c["name"] for c in plan_54["cells"]))
            (BUILD / f"expected_{s5_4_states.set_name(run)}.json").write_text(json.dumps(dict(
                e22, stage=f"S5.4, run {run}: under the member {s5_4_states.MEMBER} of s5a, {len(plan_54['cells'])} cells of ordinary LUTs at {sites} turned over by a write and turned back by a second",
                params=[f"{w:08x}" for w in p54],
                pl_design={"sha256": member["sha256"], "bytes": member["bytes"], "file": f"build/pl/{member['file']}", "card_name": member["file"],
                           "note": f"the probe design s5a (pl/s5a) with the contents of the member {s5_4_states.MEMBER}, built here and loaded as an opaque file"},
                list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_54["reads"])], acc=[f"{w:08x}" for w in plan_54["acc"]],
                wblk=[f"{w:08x}" for w in plan_54["wblk"]], records=plan_54["records"], result_words=plan_54["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_54["records"], plan_54["result_words"])]),
                indent=1) + "\n")
        # BRAM.12 to BRAM.14 (docs/bram_plan.md, sections 39 to 41): twenty sets, stage 10 under bram_b — the three lists
        # from host/bramw_states.py for each run, made from the table of BRAM.7. The envelope and the reference frame are
        # those of the sets of BRAM.6 to BRAM.10.
        import bramw_states
        table_w = bramw_states.stored_table(design_h)
        plans_w = kept(BUILD / "bramw_plans.pickle", key_w(design_h, census, table_w),
                       lambda: {name: {k: v for k, v in bramw_states.plan_of(step, run, design_h, census, table_w).items() if k in OF_A_PLAN_W}
                                for name, (step, run) in bramw_states.SETS.items()})
        for name_w, (step_w, run_w) in bramw_states.SETS.items():
            plan_w = plans_w[name_w]
            pw = [0] * 32
            pw[0:10] = [0x31504D53, 1, 10, min(block0), ph[4], 0xB99, 0, len(plan_w["states"]), 0, 0x00200000]
            pw[15] = 2 << 8
            pw[16], pw[18], pw[19] = len(plan_w["reads"]), len(plan_w["entries"]), plan_w["may_write"]
            pw[20], pw[21], pw[22] = plan_w["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
            pw[24], pw[25], pw[26] = PL_BASE, PL_BASE + 0x1F, int(design_h["id"], 16)
            pw[28:32] = slcr
            self.assertEqual([pw[k] for k in (0, 1, 3, 4, 5, 6, 8, 9, 15, 24, 25, 26, 28, 29, 30, 31)], [ph[k] for k in (0, 1, 3, 4, 5, 6, 8, 9, 15, 24, 25, 26, 28, 29, 30, 31)],
                             "a set of the write side differs from the sets of the read side in more than the stage and its lists")
            what_w = ("a frame sent back as it was read: " + ", ".join(f"{w['address']:#010x}" for w in plan_w["write"]) if step_w == 12 else
                      f"{len(plan_w['cells'])} cell(s) of " + ", ".join(dict.fromkeys(c["name"] for c in plan_w["cells"])) + ", each turned over by a write and turned back by another"
                      + (" — the clock of the memories stopped for each write" if plan_w["clock_stopped_for_a_write"] else "")
                      + (" — the first two writes with the cell in the second frame of their stream" if plan_w["second_frame"] else ""))
            (BUILD / f"expected_{name_w}.json").write_text(json.dumps(dict(
                e22, stage=f"BRAM.{step_w}, run {run_w}: under bram_b, the memories holding {plan_w['content']} — {what_w}",
                params=[f"{w:08x}" for w in pw],
                pl_design={"sha256": built_h["bitstream"]["sha256"], "bytes": built_h["bitstream"]["bytes"], "file": "build/pl/bram_b.bit", "card_name": "bram_b.bit",
                           "note": "the probe design bram_b (pl/bram_b), built here and loaded as an opaque file"},
                list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_w["reads"])], acc=[f"{w:08x}" for w in plan_w["acc"]],
                wblk=[f"{w:08x}" for w in plan_w["wblk"]], records=plan_w["records"], result_words=plan_w["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_w["records"], plan_w["result_words"])]),
                indent=1) + "\n")
        # BRAM.16, BRAM.17 and BRAM.14 made again (docs/bram_plan.md, sections 48 and 53): the two sets of the search, made from
        # the table and the frames BRAM.6 stored; and, once the search's chain has written what it found, the three sets of
        # BRAM.17 and the fifteen of BRAM.14, each write with the place of its memory. Until then there are no such sets.
        import bramp_states
        import bramw_judge
        found_p = json.loads(bramp_states.PLACES.read_text()) if bramp_states.PLACES.is_file() else None

        def plans_p_made() -> dict:
            frames_p = bramw_judge.stored_base(bramp_states.CONTENT[bramp_states.SEARCH])["frames"]
            places_p = None if found_p is None else bramp_states.places_from(found_p)
            return {name: {k: v for k, v in bramp_states.plan_of(step, run, design_h, census, table_w, frames=frames_p, places=places_p).items()
                           if k in OF_A_PLAN_W + ("kind", "side", "search", "gap", "the_places")}
                    for name, (step, run) in bramp_states.SETS.items() if step == bramp_states.SEARCH or found_p is not None}
        plans_p = kept(BUILD / "bramp_plans.pickle", key_w(design_h, census, table_w) + hashlib.sha256(json.dumps(found_p, sort_keys=True).encode()).hexdigest(), plans_p_made)
        for stale_p in BUILD.glob("expected_bram_1[467]*_*.json"):          # a set of a search that is no longer stored is no set
            if stale_p.stem[len("expected_"):] in bramp_states.SETS and stale_p.stem[len("expected_"):] not in plans_p:
                stale_p.unlink()
        for name_p, plan_p in plans_p.items():
            step_p, run_p = bramp_states.SETS[name_p]
            pp = [0] * 32
            pp[0:10] = [0x31504D53, 1, 10, min(block0), ph[4], 0xB99, 0, len(plan_p["states"]), 0, 0x00200000]
            pp[15] = 2 << 8
            pp[16], pp[18], pp[19] = len(plan_p["reads"]), len(plan_p["entries"]), plan_p["may_write"]
            pp[20], pp[21], pp[22] = plan_p["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
            pp[24], pp[25], pp[26] = PL_BASE, PL_BASE + 0x1F, int(design_h["id"], 16)
            pp[28:32] = slcr
            self.assertTrue(pp[19] >> 31, "a set of these steps may send a bit other than it reads, and its word says so")
            c_p = plan_p["cells"][0]
            what_p = (f"the search, the {plan_p['side']} side: one cell of {c_p['name']} turned over by each of {plan_p['writes']} writes, each with one bit of the "
                      f"{len(plan_p['gap'])} between the cells of two memories sent other than it reads" if step_p == bramp_states.SEARCH else
                      f"{len(plan_p['cells'])} cell(s) of " + ", ".join(dict.fromkeys(c["name"] for c in plan_p["cells"])) + ", each turned over by a write and turned back "
                      "by another, each write with the place of its memory sent other than it reads"
                      + (" — the clock of the memories stopped for each write" if plan_p["clock_stopped_for_a_write"] else "")
                      + (" — the first two writes with the cell in the second frame of their stream" if plan_p["second_frame"] else ""))
            (BUILD / f"expected_{name_p}.json").write_text(json.dumps(dict(
                e22, stage=f"BRAM.{step_p}, run {run_p}: under bram_b, the memories holding {plan_p['content']} — {what_p}",
                params=[f"{w:08x}" for w in pp],
                pl_design={"sha256": built_h["bitstream"]["sha256"], "bytes": built_h["bitstream"]["bytes"], "file": "build/pl/bram_b.bit", "card_name": "bram_b.bit",
                           "note": "the probe design bram_b (pl/bram_b), built here and loaded as an opaque file"},
                list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_p["reads"])], acc=[f"{w:08x}" for w in plan_p["acc"]],
                wblk=[f"{w:08x}" for w in plan_p["wblk"]], records=plan_p["records"], result_words=plan_p["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_p["records"], plan_p["result_words"])]),
                indent=1) + "\n")
        # BRAM.18, the search made again (docs/bram_plan.md, sections 60 to 62): two sets, a run for a side — the lists of
        # host/bramr_states.py, which are the lists the experiment's two runs were made with. The envelope is the search's.
        import bramr_states
        plans_r = kept(BUILD / "bramr_plans.pickle", key_w(design_h, census, table_w),
                       lambda: {name: {k: v for k, v in bramr_states.plan(side, design_h, census, table_w,
                                                                           bramw_judge.stored_base(bramp_states.CONTENT[bramp_states.SEARCH])["frames"]).items()
                                       if k in OF_A_PLAN_W + ("kind", "side", "gap")}
                                for name, side in bramr_states.SETS.items()})
        for name_r, plan_r in plans_r.items():
            pr = [0] * 32
            pr[0:10] = [0x31504D53, 1, 10, min(block0), ph[4], 0xB99, 0, len(plan_r["states"]), 0, 0x00200000]
            pr[15] = 2 << 8
            pr[16], pr[18], pr[19] = len(plan_r["reads"]), len(plan_r["entries"]), plan_r["may_write"]
            pr[20], pr[21], pr[22] = plan_r["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
            pr[24], pr[25], pr[26] = PL_BASE, PL_BASE + 0x1F, int(design_h["id"], 16)
            pr[28:32] = slcr
            self.assertTrue(pr[19] >> 31, "a set of the search made again may send a bit other than it reads, and its word says so")
            c_r = plan_r["cells"][0]
            (BUILD / f"expected_{name_r}.json").write_text(json.dumps(dict(
                e22, stage=f"BRAM.{bramr_states.STEP}, the search made again, the {plan_r['side']} side: under bram_b, the memories holding {plan_r['content']} — one cell of "
                           f"{c_r['name']} and the {len(plan_r['gap'])} bits between the cells of two memories in {c_r['address']:#010x}: each bit asked with the cell turned "
                           f"over and then sent back, {plan_r['writes']} writes",
                params=[f"{w:08x}" for w in pr],
                pl_design={"sha256": built_h["bitstream"]["sha256"], "bytes": built_h["bitstream"]["bytes"], "file": "build/pl/bram_b.bit", "card_name": "bram_b.bit",
                           "note": "the probe design bram_b (pl/bram_b), built here and loaded as an opaque file"},
                list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_r["reads"])], acc=[f"{w:08x}" for w in plan_r["acc"]],
                wblk=[f"{w:08x}" for w in plan_r["wblk"]], records=plan_r["records"], result_words=plan_r["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_r["records"], plan_r["result_words"])]),
                indent=1) + "\n")
        # S5.6 (docs/s5_plan.md, sections 21 and 22): thirty sets, stage 10 under the family s5b — six that write nothing, one a
        # member, and 24 of sixteen LUTs each; the three lists from host/s5_6_states.py. None has what hangs on what.
        import s5_6_states
        design_6 = json.loads(s5_6_states.DESIGN.read_text())
        built_6 = json.loads((ROOT / "pl" / "s5b" / "build.json").read_text())
        plans_6 = [(s5_6_states.set_of(m), s5_6_states.plan_as_loaded(m, design_6, census, table_5),
                    f"S5.6, part 1: the member {m} of s5b as loaded — the base readings, each bit of the address register turned alone, the die's number; no write")
                   for m in s5_6_states.MEMBERS]
        plans_6 += [(s5_6_states.set_name(run), plan_56,
                     f"S5.6, part 2, run {run}: under the member {plan_56['member']} of s5b, the LUTs {plan_56['luts'][0]} to {plan_56['luts'][-1]} "
                     f"({', '.join(dict.fromkeys(c['name'] for c in plan_56['cells']))}), each turned over at address 0 by a write and turned back by a second")
                    for run in range(s5_6_states.RUNS) for plan_56 in [s5_6_states.plan(run, design_6, census, table_5)]]
        for name_6, plan_56, what_6 in plans_6:
            member = built_6["members"][plan_56["member"]]
            p56 = [0] * 32
            p56[0:10] = [0x31504D53, 1, 10, min(block0), max(block0), 0xB99, 0, len(plan_56["states"]), 0, 0x00200000]
            p56[15] = 2 << 8
            p56[16], p56[18], p56[19] = len(plan_56["reads"]), len(plan_56["entries"]), plan_56["may_write"]
            p56[20], p56[21], p56[22] = plan_56["writes"], int(under["IDCODE"], 16) & 0x0FFFFFFF, int(under["CTL0"], 16)
            p56[24], p56[25], p56[26] = PL_BASE, PL_BASE + 0x1F, int(design_6["id"], 16)
            p56[28:32] = slcr
            (BUILD / f"expected_{name_6}.json").write_text(json.dumps(dict(
                e22, stage=what_6, params=[f"{w:08x}" for w in p56],
                pl_design={"sha256": member["sha256"], "bytes": member["bytes"], "file": f"build/pl/{member['file']}", "card_name": member["file"],
                           "note": f"the probe design s5b (pl/s5b) with the contents of the member {plan_56['member']}, built here and loaded as an opaque file"},
                list=[f"{w:08x}" for w in s2_2_shares.list_words(plan_56["reads"])], acc=[f"{w:08x}" for w in plan_56["acc"]],
                wblk=[f"{w:08x}" for w in plan_56["wblk"]], records=plan_56["records"], result_words=plan_56["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan_56["records"], plan_56["result_words"])]),
                indent=1) + "\n")
        # No part of the memory map bounds the image: it is loaded at 0x02000000 and the next thing above it is the PL
        # design at 0x04000000. The bound is a guard against an image that has grown by accident; it was 16 KiB until
        # stage 8 (16,360 bytes) came within 24 bytes of it.
        self.assertLess(len(self.bin), 32768)


if __name__ == "__main__":
    unittest.main()
