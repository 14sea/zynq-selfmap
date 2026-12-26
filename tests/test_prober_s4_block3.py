"""The image's change of BRAM.15, on the twin — docs/bram_plan.md, sections 51 and 53; prober/sm.h, prober/sm_core.c.

Six things were changed in one image. Here, each on the twin:

  A  the write block's third form: twenty-four places, and a third kind of them — a place whose bits an entry may name
     to be sent as the other value than reading B has. That it says what the second form says where nothing new is
     asked; what is refused before anything is touched; that a bit so named goes out turned over and no other does;
     and that the entry, the block and the run's word are held again when the write is made.
  B  the barrier: passed before a transfer is queued and after its wait has ended, in every stage.
  C  the L2 cache's control word: a gate of every stage.
  D  a word of the list of reads held again when it is used.
  E  RBCRC_EN in the run's word for COR1 and in what COR1 read; SEU_EN is tests/test_prober_s2.py's.
  F  the guard after a DESYNC, and the host's copy of it.

A block of the first or the second form is taken exactly as before (tests/test_prober_s4.py and
tests/test_prober_s4_block2.py, unchanged)."""
from __future__ import annotations

import json
import os
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("SELFMAP_NO_BOARD", "1")
import packets  # noqa: E402
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_block2 as b2  # noqa: E402
import s4_block3 as b3  # noqa: E402
import test_prober_packets as TP  # noqa: E402
import test_prober_s4 as T  # noqa: E402
from test_prober_s2_3 import DESIGN, ram_map  # noqa: E402
from test_prober_s4 import AT_DATA, C_W_GATE, C_W_NOT_AS_SENT, C_W_REFUSED, COR1, F, FRAME, S_DONE, S_STOP_WRITE, Run, refused  # noqa: E402
from test_prober_s4_block2 import NEXT, OTHER, UP, UP_BIT, place, reads_only, same_but_for_the_poll_word  # noqa: E402

N_PLACES, PLACES, N_ENTRIES, ENTRIES = 6, 7, b3.WB_N_ENTRIES, b3.WB_ENTRIES   # where the block has them (prober/sm.h)
MAY_OTHER = b3.PL_WRITE_OTHER
FULL = 0xFFFFFFFF
S_GATE_L2, S_STOP_LIST = 0x106, 0xC00
L2C = 0xF8F02100
X, Y = b2.bit_of(7, 5), b2.bit_of(9, 30)               # two bits of the frame written that are nothing in the made-up device
Z = b2.bit_of(b2.second(9), 2)                         # and one of the frame after it


def blk(flip: int = st.FLIP_NONE, names=(), other=(), named=(), flips=None, writes: int = 1, fars=(F,), entries=None) -> list[int]:
    """A block of the third form: `writes` entries at F, each with the flip and the names; the bits `other` in places
    of the third kind, the bits `named` in places of the second, the flip in a place of the first."""
    flips = [place(flip)] if flips is None and flip != st.FLIP_NONE else list(flips or [])
    return b3.write_block(list(fars), flips, [place(n) for n in named], [place(n) for n in other],
                          [(F, flip, tuple(names))] * writes if entries is None else entries)


def may(kind: str = st.LOADED, entries=None) -> int:
    """The run's word of what it may write, with the bit that lets a bit be sent other than it reads."""
    return st9.may_write(st.accesses(kind, DESIGN, UP if kind in st.FLIPS else None) if entries is None else entries, DESIGN) | MAY_OTHER


def turned(words: list[int], *bits: int) -> list[int]:
    out = list(words)
    for b in bits:
        out[b >> 8] ^= 1 << (b & 0xFF)
    return out


def syncs(r) -> int:
    return int([e for e in r.lines if e[0] == "SYNCS"][0][1])


class TheThirdFormWhereNothingNewIsAsked(unittest.TestCase):
    def test_a_block_that_says_what_one_of_the_first_form_says_gives_the_same_result(self):
        for kind, block in ((st.LOADED, blk()), (st.UP, blk(flip=UP_BIT, writes=2))):
            with self.subTest(kind=kind):
                first, third = Run(kind), Run(kind, wblk=block)
                self.assertEqual((first.status, third.status, first.written, third.written), (S_DONE, S_DONE, third.written, first.written))
                self.assertEqual((block[0], len(block)), (b3.WBLK3_MAGIC, ENTRIES + b2.ENTRY_WORDS * len(first.written)))
                self.assertTrue(same_but_for_the_poll_word(first, third))

    def test_a_name_in_a_place_of_the_second_kind_is_what_it_is_in_the_second_form(self):
        """Sent as it was read; set down at reading C and not held."""
        for fault, names in (("wother@1", (OTHER,)), ("wnext@1", (NEXT,)), ("wother@1,wnext@1", (NEXT, OTHER))):
            second = Run(fault=fault, wblk=b2.write_block([F], [], [place(n) for n in names], [(F, st.FLIP_NONE, names)]))
            third = Run(fault=fault, wblk=blk(names=names, named=names))
            self.assertEqual((second.status, third.status, third.violations), (S_DONE, S_DONE, []))
            self.assertTrue(same_but_for_the_poll_word(second, third))
            w = third.write_at()
            b = third.rec(w - 1)["frames"]
            self.assertEqual(third.rec(w)["stream"], T.stream(F, b[0] + b[1]), "nothing is sent other than it was read")
        self.assertEqual(Run(fault="wother@1", wblk=blk(names=(NEXT,), named=(NEXT,))).status, S_STOP_WRITE | C_W_NOT_AS_SENT, "and a bit that is not named still ends the run")

    def test_the_run_s_word_may_have_the_bit_and_the_block_ask_for_nothing(self):
        r = Run(wblk=blk(), w19=may())
        self.assertEqual((r.status, len(r.written)), (S_DONE, 1))


class SentOther(unittest.TestCase):
    """A bit named in a place of the third kind: it goes out as the other value than reading B has, it alone."""

    def test_the_stream_is_reading_b_with_the_named_bits_turned_over(self):
        for names in ((X,), (X, Y), (X, Y, Z), (Z,)):
            with self.subTest(names=names):
                r = Run(wblk=blk(names=names, other=names), w19=may())
                self.assertEqual((r.status, len(r.written), r.violations), (S_DONE, 1, []))
                w = r.write_at()
                b = r.rec(w - 1)["frames"]
                self.assertEqual(r.rec(w)["stream"], T.stream(F, turned(b[0] + b[1], *names)))
                c = r.rec(w + 1)["frames"]
                in_first = [n for n in names if n >> 8 < FRAME]
                self.assertEqual(c[0], turned(b[0], *in_first), "the frame written holds them as they were sent")
                self.assertEqual(c[1], b[1], "the twin does not write the last frame of a stream: a bit of it reads as it did, and is set down")

    def test_beside_the_flip(self):
        """S4.2's run — one cell turned over by a write and turned back by a second — with a bit sent other in each
        write: the first sends it turned over, the second finds it so and sends it back."""
        r = Run(st.UP, wblk=blk(flip=UP_BIT, names=(X,), other=(X,), writes=2), w19=may(st.UP))
        self.assertEqual((r.status, len(r.written), r.violations), (S_DONE, 2, []))
        first, second = [i for i in range(r.n_records) if r.rec(i)["kind"] == T.KIND_WRITE]
        for w in (first, second):
            b = r.rec(w - 1)["frames"]
            self.assertEqual(r.rec(w)["stream"], T.stream(F, turned(b[0] + b[1], UP_BIT, X)))
        self.assertEqual(r.rec(second + 1)["frames"], r.rec(first - 1)["frames"], "after the second both are what they were")

    def test_a_cell_turned_and_named_and_a_bit_sent_other(self):
        """What the search of BRAM.16 asks of an entry: its flip, the same bit named in a place of the second kind — so
        that a cell that does not keep its write does not end the run — and one bit sent other. The device does not
        take the write: reading C has the frame as it was, and the run goes on."""
        entries = reads_only(st.accesses(st.UP, DESIGN, UP))
        block = b3.write_block([F], [place(UP_BIT)], [place(UP_BIT)], [place(X)], [(F, UP_BIT, (UP_BIT, X))] * 2)
        for fault, bit_after in (("", 1), ("wignored@1,wignored@2", 0)):
            r = Run(entries=entries, wblk=block, fault=fault, w19=may(entries=entries))
            self.assertEqual((r.status, len(r.written), r.violations), (S_DONE, 2, []), fault)
            w = r.write_at()
            b, c = r.rec(w - 1)["frames"], r.rec(w + 1)["frames"]
            self.assertEqual(r.rec(w)["stream"], T.stream(F, turned(b[0] + b[1], UP_BIT, X)))
            self.assertEqual((c[0][UP["word"]] ^ b[0][UP["word"]]) >> UP["bit"] & 1, bit_after, "whether the cell kept its write is in reading C")

    def test_a_bit_sent_other_is_set_down_at_reading_c_and_no_other_bit_is(self):
        """The fault turns bit 16 of word 3 of the frame written after the write. Where the entry names that bit — to
        be sent other — reading C has it as it was read before, not as sent, and the run goes on; where the entry
        names another, it ends."""
        r = Run(fault="wother@1", wblk=blk(names=(OTHER,), other=(OTHER,)), w19=may())
        self.assertEqual((r.status, len(r.written)), (S_DONE, 1))
        w = r.write_at()
        self.assertEqual(r.rec(w + 1)["frames"], r.rec(w - 1)["frames"], "sent turned over, turned again by the fault")
        r = Run(fault="wother@1", wblk=blk(names=(X,), other=(X,)), w19=may())
        self.assertEqual((r.status, len(r.written)), (S_STOP_WRITE | C_W_NOT_AS_SENT, 1))

    def test_the_bounds(self):
        """A word of the buffer that is not reading B with the flip and the bits named to be sent other: refused before
        anything is sent — at the word of such a bit as at every other."""
        block = blk(flip=UP_BIT, names=(X, Z), other=(X, Z), writes=2)
        good = Run(st.UP, wblk=block, w19=may(st.UP))
        w = good.write_at()
        for i in (AT_DATA, AT_DATA + (X >> 8), AT_DATA + UP["word"], AT_DATA + FRAME - 1, AT_DATA + FRAME, AT_DATA + (Z >> 8), AT_DATA + b2.DATA_WORDS - 1):
            r = Run(st.UP, wblk=block, w19=may(st.UP), fault=f"wbuf@{i}")
            self.assertEqual((r.status, r.written, r.rec(w)["code"], r.n_records), (S_STOP_WRITE | C_W_REFUSED, [], C_W_REFUSED, w + 1), f"word {i}")
            self.assertEqual(r.rec(w)["guard"] & 0xFF, 0x24 if i < AT_DATA + FRAME else 0x25, f"word {i}")
            self.assertEqual([j for j in range(T.WORDS) if r.rec(w)["stream"][j] != good.rec(w)["stream"][j]], [i])

    def test_twenty_four_places_and_the_longest_block(self):
        places = [(F, w, 1) for w in range(8)]
        named = [(F, w, 2) for w in range(8)]
        other = [(F, w, 4) for w in range(7)] + [place(X)]
        block = b3.write_block([F], places, named, other, [(F, st.FLIP_NONE, (X,))] * st.MAX_WRITES)
        self.assertEqual((block[N_PLACES], len(block)), (b3.MAX_PLACES, b3.WORDS_MAX))
        entries = st.accesses(st.LOADED, DESIGN)
        self.assertEqual(st.n_writes(entries), 1)
        r = Run(wblk=block, w19=may())
        self.assertEqual((r.status, len(r.written)), (S_DONE, 1), "the last place of the twenty-four is the one that lets the bit be named")


class Refused(unittest.TestCase):
    """What is refused of a block of the third form, and of a run's word, before anything is touched."""

    def test_the_mark_and_the_form(self):
        b = blk(); b[0] = b3.WBLK3_MAGIC + (1 << 24)
        self.assertTrue(refused(Run(wblk=b)), "a fourth mark")
        b = b2.write_block([F], [], [], [(F, st.FLIP_NONE, ())]); b[0] = b3.WBLK3_MAGIC
        self.assertTrue(refused(Run(wblk=b)), "a block of the second form under the third's mark: its count of entries is looked for behind twenty-four places")
        b = blk(); b[0] = b2.WBLK2_MAGIC
        self.assertTrue(refused(Run(wblk=b)), "and the other way round")

    def test_a_bit_sent_other_needs_the_run_s_word(self):
        self.assertTrue(refused(Run(wblk=blk(other=(X,)))), "a place of the third kind, and the run's word does not allow it")
        self.assertTrue(refused(Run(wblk=blk(names=(X,), other=(X,)))), "a bit named in it too")
        self.assertEqual(Run(wblk=blk(other=(X,)), w19=may()).status, S_DONE, "with the word it is taken")

    def test_the_run_s_word_needs_a_block_of_the_third_form(self):
        self.assertTrue(refused(Run(w19=may())), "a block of the first form")
        self.assertTrue(refused(Run(wblk=b2.write_block([F], [], [], [(F, st.FLIP_NONE, ())]), w19=may())), "a block of the second form")
        plain = st.accesses(st.NONE, DESIGN)
        self.assertEqual(Run(entries=plain).status, S_DONE)
        self.assertTrue(refused(Run(entries=plain, w19=may(entries=plain))), "a run of stage 10 that writes nothing")
        self.assertEqual(Run(entries=plain, w2=9, w20=0, w21=0, w22=0, w23=0).status, S_DONE)
        self.assertTrue(refused(Run(entries=plain, w2=9, w20=0, w21=0, w22=0, w23=0, w19=may(entries=plain))), "stage 9")

    def test_a_place(self):
        for word, why in ((b3.WP_OTHER | b2.DATA_WORDS, "a word the two frames do not have"), (b3.WP_OTHER | b2.WP_NAMED | 7, "of two kinds"),
                          (0x400 | 7, "a bit above the kinds"), (0x10000 | b3.WP_OTHER | 7, "a bit far above"), (FULL, "all ones")):
            b = blk(names=(X,), other=(X,)); b[PLACES + 1] = word
            self.assertTrue(refused(Run(wblk=b, w19=may())), why)
        b = blk(other=(b2.bit_of(b2.DATA_WORDS - 1, 0),))
        self.assertEqual(Run(wblk=b, w19=may()).status, S_DONE, "the last word of the second frame is one")
        b = b3.write_block([F, F + 1], [], [], [(F + 1, 7, 1)], [(F, st.FLIP_NONE, ())]); b[1] = 1
        self.assertTrue(refused(Run(wblk=b, w19=may())), "a place at an address the block does not name")
        b = b2.write_block([F], [], [place(X)], [(F, st.FLIP_NONE, (X,))]); b[PLACES + 1] = b3.WP_OTHER | 7
        self.assertTrue(refused(Run(wblk=b, w19=may())), "the second form has no third kind")

    def test_a_name(self):
        for name, other, why in (
                (X, [], "no place"),
                (X, [(F, 7, FULL & ~(1 << 5))], "the place's mask has not the bit"),
                (X, [(F, 8, FULL)], "the place lists another word"),
                (X, [(F, b2.second(7), FULL)], "the place lists that word of the other frame"),
                (Z, [(F, 9, FULL)], "the same, the other way round"),
                (7 << 8 | 32, [(F, 7, FULL)], "a bit a word does not have"),
                (b2.DATA_WORDS << 8, [(F, b2.DATA_WORDS - 1, FULL)], "a word the two frames do not have"),
                (0x10000 | X, [(F, 7, FULL)], "a word far above")):
            for slot in range(b2.MAX_NAMES):
                b = b3.write_block([F], [], [], other, [(F, st.FLIP_NONE, ())])
                b[ENTRIES + 2 + slot] = name
                self.assertTrue(refused(Run(wblk=b, w19=may())), f"{why}, as name {slot}")
        b = b3.write_block([F, F + 3], [], [], [(F + 3, 7, FULL)], [(F, st.FLIP_NONE, ())])
        b[ENTRIES + 2] = X
        self.assertTrue(refused(Run(wblk=b, w19=may())), "the place is of another address")
        b = b3.write_block([F], [], [], [(F, 7, FULL)], [(F, st.FLIP_NONE, ())] * 2)
        b[ENTRIES + b2.ENTRY_WORDS + 4] = b2.bit_of(8, 0)
        self.assertTrue(refused(Run(wblk=b, w19=may())), "the names of every entry are held, not the first's only")

    def test_a_bit_listed_by_places_of_both_kinds_cannot_be_named(self):
        b = b3.write_block([F], [], [place(Y)], [place(X)], [(F, st.FLIP_NONE, (X,))])
        self.assertEqual(Run(wblk=b, w19=may()).status, S_DONE)
        b[PLACES + 1], b[PLACES + 2] = b2.WP_NAMED | (X >> 8), 1 << (X & 0xFF)      # the place of the second kind now lists X as well
        self.assertTrue(refused(Run(wblk=b, w19=may())), "sent as read, or as the other value: the block does not say which")

    def test_an_entry_that_cannot_be(self):
        b = blk(names=(X, Y), other=(X, Y))
        for slot, why in ((3, "the second name is the first"), (4, "the third name is the first")):
            twice = list(b); twice[ENTRIES + slot] = X
            self.assertTrue(refused(Run(wblk=twice, w19=may())), why)
        twice = blk(names=(OTHER, NEXT), named=(OTHER, NEXT)); twice[ENTRIES + 3] = OTHER
        self.assertTrue(refused(Run(wblk=twice)), "a name twice in places of the second kind is refused as well, in this form")
        entries = reads_only(st.accesses(st.UP, DESIGN, UP))
        undone = b3.write_block([F], [place(UP_BIT)], [], [place(UP_BIT)], [(F, UP_BIT, ())] * 2)
        self.assertEqual(Run(entries=entries, wblk=undone, w19=may(entries=entries)).status, S_DONE, "a place of each kind lists the bit, and no entry names it")
        undone[ENTRIES + 2] = UP_BIT
        self.assertTrue(refused(Run(entries=entries, wblk=undone, w19=may(entries=entries))), "the bit of the flip named to be sent other: the two would undo one another")

    def test_the_counts(self):
        most = blk(writes=st.MAX_WRITES)
        self.assertEqual((len(most), Run(wblk=most).status), (b3.WORDS_MAX, S_DONE), "128 entries are taken")
        b = most + [F, st.FLIP_NONE] + [b2.NAME_NONE] * b2.MAX_NAMES
        b[N_ENTRIES] = st.MAX_WRITES + 1
        self.assertTrue(refused(Run(wblk=b)), "129 are not")
        b = blk(); b[N_ENTRIES] = 0
        self.assertTrue(refused(Run(wblk=b)), "a block with no entry")
        b = b3.write_block([F], [(F, w, 1) for w in range(b3.MAX_PLACES)], [], [], [(F, st.FLIP_NONE, ())])
        self.assertEqual(Run(wblk=b).status, S_DONE, "twenty-four places are taken")
        b[N_PLACES] = b3.MAX_PLACES + 1                 # the twenty-fifth "place" is (the count of entries, the entry's address, its flip)
        self.assertTrue(refused(Run(wblk=b)), "twenty-five places")

    def test_rbcrc_en_in_the_run_s_word_for_cor1(self):
        """Section 51.6: the word a run gives for COR1 is what COR1 must read before a write. The host refuses a word
        with RBCRC_EN; so does the image, whatever the register reads."""
        for creg in ("", f"cor1:{COR1 | 0x100:x}"):
            self.assertTrue(refused(Run(w23=COR1 | 0x100, creg=creg)), creg)
        self.assertEqual(Run(w23=COR1 | 0x200, creg=f"cor1:{COR1 | 0x200:x}").status, S_DONE, "another bit of the word is nothing to it")


class HeldAgainWhenTheWriteIsMade(unittest.TestCase):
    """The block and the parameters lie in memory. What the start held them to is held again at the write: the twin's
    faults change a word once a transfer has been made."""

    def test_an_entry_that_names_a_bit_twice(self):
        good = Run(wblk=blk(names=(X,), other=(X,)), w19=may())
        r = Run(wblk=blk(names=(X,), other=(X,)), w19=may(), fault="blktwice")
        w = good.write_at()
        self.assertEqual((r.status, r.written, r.rec(w)["code"], r.rec(w)["guard"] & 0xFF), (S_STOP_WRITE | C_W_REFUSED, [], C_W_REFUSED, 0x26))
        self.assertEqual(r.rec(w)["stream"], good.rec(w)["stream"], "the buffer was built; it was not sent")

    def test_the_run_s_word_without_the_bit(self):
        r = Run(wblk=blk(names=(X,), other=(X,)), w19=may(), fault="parother")
        w = r.write_at()
        self.assertEqual((r.status, r.written, r.rec(w)["code"], r.rec(w)["guard"] & 0xFF), (S_STOP_WRITE | C_W_REFUSED, [], C_W_REFUSED, 0x26))
        self.assertEqual(Run(wblk=blk(named=(X,), names=(X,)), w19=may(), fault="parother").status, S_DONE, "an entry that sends nothing other has no need of the bit")

    def test_the_block_s_own_words(self):
        """The faults of the first two forms, where the third has the words they change."""
        for fault, reason in (("blkfar", 0x21), ("blkflip", 0x23)):
            r = Run(st.UP, wblk=blk(flip=UP_BIT, writes=2), fault=fault)
            w = r.write_at()
            self.assertEqual((r.status, r.written, r.rec(w)["guard"] & 0xFF), (S_STOP_WRITE | C_W_REFUSED, [], reason), fault)
        r = Run(wblk=blk(names=(X,), other=(X,), named=(OTHER,)), w19=may(), fault="blkname,wnext@1")
        self.assertEqual((r.status, len(r.written)), (S_STOP_WRITE | C_W_NOT_AS_SENT, 1), "a name that reads as a bit no place lists names nothing: the bit is held")

    def test_cor1_read_with_rbcrc_en(self):
        """The fourth gate of a write: COR1 as it was read before the first state has RBCRC_EN. The start refuses a
        word for COR1 with the bit, so the gate is reached only where the word changed after it."""
        with_bit = f"cor1:{COR1 | 0x100:x}"
        r = Run(creg=with_bit)
        w = r.write_at()
        self.assertEqual((r.status, r.written, r.rec(w)["code"], r.rec(w)["guard"]), (S_STOP_WRITE | C_W_GATE, [], C_W_GATE, 3), "COR1 is not the run's word")
        r = Run(creg=with_bit, fault="parcor1")
        self.assertEqual((r.status, r.written, r.rec(w)["code"], r.rec(w)["guard"]), (S_STOP_WRITE | C_W_GATE, [], C_W_GATE, 4), "it is the word, and has the bit")
        self.assertFalse(any(r.rec(w)["stream"]), "no stream was built")
        self.assertEqual(Run(fault="parcor1").rec(w)["guard"], 3, "the word with the bit and the register without")


class TheBarrier(unittest.TestCase):
    """Section 51.3. The twin counts the times the door is passed, and holds the order itself: a transfer queued with
    a store to memory no barrier stands behind, or a word of memory read after a transfer with none between, is a
    VIOLATION in its log — which every test of a run's violations in every file then holds."""

    def runs(self):
        import test_prober_s1b0 as T2
        import test_prober_s1b0b as T3
        import test_prober_s1b1 as T4
        import test_prober_s2 as T6
        import test_prober_s2_2 as T8
        import test_prober_s2_3 as T9
        import test_prober_twin as T1
        return {"stage 1": T1.Run(), "stage 2": T2.Run(), "stage 3": T3.Run(), "stage 4": T4.Run(), "stage 6": T6.Run(6), "stage 7": T6.Run(7),
                "stage 8": T8.Run(), "stage 9": T9.Run(), "stage 10": Run(st.UP), "stage 10, a bit sent other": Run(wblk=blk(names=(X,), other=(X,)), w19=may())}

    def test_twice_for_every_transfer_and_no_violation(self):
        for name, r in self.runs().items():
            with self.subTest(run=name):
                dmas = sum(1 for e in r.lines if e[0] == "DMA")
                self.assertGreater(dmas, 1)
                self.assertEqual((syncs(r), r.violations), (2 * dmas, []))

    def test_one_before_and_one_after_each(self):
        """In the twin's log a transfer is the write of its length to the register that queues it. The barrier leaves
        no line; the count at the end and the two order checks hold it. Here the order checks are shown to bite: a
        run in which the prober reads a word of what a transfer delivered is clean, so the barrier after the wait
        was passed before it; and the log of a clean run has stores to the buffer before every transfer."""
        r = Run(st.UP)
        self.assertEqual(r.violations, [])
        self.assertEqual(syncs(r) % 2, 0)

    def test_a_transfer_that_does_not_end_is_followed_by_the_barrier_too(self):
        r = Run(fault="timeout@3")
        dmas = sum(1 for e in r.lines if e[0] == "DMA")
        self.assertEqual((syncs(r), r.violations), (2 * dmas, []))


class TheL2Gate(unittest.TestCase):
    """Section 51.4: the cache's control word is read first, in every stage; with the cache on the run ends there —
    one read of a register of the PS, the two status words for the header, and nothing else."""

    def test_every_stage_ends_at_it_before_anything_of_the_port_is_looked_at(self):
        import test_prober_s1b0 as T2
        import test_prober_s1b0b as T3
        import test_prober_s1b1 as T4
        import test_prober_s2 as T6
        import test_prober_s2_2 as T8
        import test_prober_s2_3 as T9
        import test_prober_twin as T1
        made = {"1": lambda f: T1.Run(f), "2": lambda f: T2.Run(f), "3": lambda f: T3.Run(f), "4": lambda f: T4.Run(f), "6": lambda f: T6.Run(6, f),
                "7": lambda f: T6.Run(7, f), "8": lambda f: T8.Run(f), "9": lambda f: T9.Run(fault=f), "10": lambda f: Run(fault=f)}
        for stage, run in made.items():
            with self.subTest(stage=stage):
                r = run("l2")
                self.assertEqual((r.status, r.rc, r.violations), (S_GATE_L2, S_GATE_L2, []))
                self.assertFalse([e for e in r.lines if e[0] in ("DMA", "WRITE")])
                self.assertEqual([(k, a) for k, a, _ in r.accesses][:1], [("R", L2C)])
                self.assertEqual({k for k, a, _ in r.accesses}, {"R"}, "nothing is written")
                self.assertNotIn(0xF8007000, [a for _, a, _ in r.accesses], "the control register of the port is not come to")
                self.assertEqual(run("l2,ctrl").status, S_GATE_L2, "before the gates of the port")
                clean = run("")
                self.assertEqual([(k, a, v) for k, a, v in clean.accesses][:1], [("R", L2C, 0)], "and a clean run reads it first, as zero")
                self.assertEqual(sum(1 for k, a, _ in clean.accesses if a == L2C), 1, "once")
                self.assertFalse([a for k, a, _ in clean.accesses if k == "W" and a >> 16 == 0xF8F0], "no register of the cache's controller is written")


class TheListHeldAgain(unittest.TestCase):
    """Section 51.5: a word of the list of reads is read from memory again when its read is made. One that is then
    not what the start held it to ends the run, with a status of its own, before a stream is built."""

    def test_a_word_that_changed_ends_the_run_before_its_read(self):
        import test_prober_s2_2 as T8
        import test_prober_s2_3 as T9
        for name, run in (("stage 8", lambda f: T8.Run(f)), ("stage 9", lambda f: T9.Run(fault=f)), ("stage 10", lambda f: Run(st.LOADED, fault=f))):
            clean = run("")
            self.assertEqual(clean.status, S_DONE)
            for fault in ("listlong@1", "listout@1", "listlong@0", "listout@2"):
                with self.subTest(stage=name, fault=fault):
                    r = run(fault)
                    self.assertEqual((r.status, r.rc, r.violations), (S_STOP_LIST, S_STOP_LIST, []))
                    self.assertLess(len(r.dmas), len(clean.dmas))
                    self.assertEqual(r.words[18], 0xFFFFFFFF, "no record is named as the one the run stopped at: the word is of no record")
                    self.assertLess(r.n_records, clean.n_records)


class AfterADesync(unittest.TestCase):
    """Section 51.7: after a DESYNC the guard takes NOOP words and no other, and so does the host's copy of it."""
    NOOP, DESYNC = 0x20000000, [0x30008001, 0x0000000D]
    RCFG = [0x30008001, 0x00000004]

    @classmethod
    def setUpClass(cls) -> None:
        TP.build()                                         # these ask the twin itself, and no run that would build it comes before them

    def session(self, far: int = 0xB99) -> list[int]:
        """A read and the stream that ends the session, one after the other: the prober sends them as two transfers."""
        stream, cleanup = TP.gen(far)
        return stream + cleanup

    def test_the_streams_the_prober_builds_have_nothing_else_there(self):
        for far in (TP.LO, 0xB99, TP.HI):
            stream, cleanup = TP.gen(far)
            self.assertNotIn(self.DESYNC[1], [stream[i + 1] for i in range(len(stream) - 1) if stream[i] == self.DESYNC[0]], "a read has no DESYNC")
            at = [i for i in range(len(cleanup) - 1) if cleanup[i:i + 2] == self.DESYNC]
            self.assertEqual((len(at), set(cleanup[at[0] + 2:])), (1, {self.NOOP}), "the stream that ends a session: one DESYNC, and behind it NOOP words")
            for words in (stream, cleanup, stream + cleanup):
                self.assertEqual((TP.guard(words), packets.readonly_problems(words, TP.LO, TP.HI, TP.MAXR)), (0, []))

    def test_both_refuse_anything_but_a_noop_after_it(self):
        _, cleanup = TP.gen(0xB99)
        for base in (self.session(), cleanup):
            end = [i for i in range(len(base) - 1) if base[i:i + 2] == self.DESYNC][0] + 2
            for more, why in (([0x28018001], "a read of a register"), (self.RCFG, "a command"), ([0x30002001, 0xB99], "an address"), (self.DESYNC, "a second DESYNC"),
                              ([0xFFFFFFFF], "a dummy word"), ([0xAA995566], "the sync word"), ([self.NOOP, 0x28018001], "the same after a NOOP"),
                              ([0x20002000], "a no-op that names a register")):
                tried = base[:end] + more + base[end:]
                first = end + [i for i, w in enumerate(more) if w != self.NOOP][0]
                self.assertEqual((TP.guard(tried) >> 8, TP.guard(tried) & 0xFF), (first + 1, 12), f"{why}: refused at that word, for that reason")
                self.assertTrue(packets.readonly_problems(tried, TP.LO, TP.HI, TP.MAXR), why)
                if more[0] not in (0xFFFFFFFF, 0xAA995566):     # a dummy or a sync word amid a stream is refused by the host as no packet at all
                    self.assertIn("after DESYNC", packets.readonly_problems(tried, TP.LO, TP.HI, TP.MAXR)[0], why)
            self.assertEqual(TP.guard(base[:end] + [self.NOOP] * 5), 0, "any number of NOOP words")
            self.assertEqual(packets.readonly_problems(base[:end] + [self.NOOP] * 5, TP.LO, TP.HI, TP.MAXR), [])

    def test_before_it_what_was_taken_is_taken(self):
        stream = self.session()
        end = [i for i in range(len(stream) - 1) if stream[i:i + 2] == self.DESYNC][0]
        tried = stream[:end] + [0x28018001] + stream[end:]
        self.assertEqual((TP.guard(tried), packets.readonly_problems(tried, TP.LO, TP.HI, TP.MAXR)), (0, []))

    def test_every_stream_of_every_stored_record_is_of_that_form(self):
        """No stream the prober ever sent on the board has anything but NOOP words after its DESYNC: every record of
        every stored result that holds a stream, read as words. A record's stream is found by its sync word; what
        lies behind the stream in the record is not the stream's and is not looked at."""
        seen = 0
        for path in sorted((ROOT / "evidence").rglob("result.bin")):
            raw = path.read_bytes()
            words = struct.unpack("<%dI" % (len(raw) // 4), raw[:len(raw) // 4 * 4])
            at = [i for i in range(len(words) - 1) if words[i] == 0x30008001 and words[i + 1] == 0x0000000D]
            for i in at:
                j = i + 2
                while j < len(words) and words[j] == self.NOOP:
                    j += 1
                self.assertGreaterEqual(j - i - 2, 2, f"{path}: word {i}")       # the NOOP words of the plan follow every DESYNC
                seen += 1
        self.assertGreater(seen, 1000)


class TheHostReadsTheThirdForm(unittest.TestCase):
    """host/s4_block3.py reads back what it makes, and refuses what the prober refuses."""

    def test_what_is_made_is_read_back(self):
        block = b3.write_block([F, F + 3], [place(UP_BIT)], [place(UP_BIT), place(NEXT)], [place(X), (F + 3, 7, 0x60)],
                               [(F, UP_BIT, (UP_BIT, X)), (F + 3, st.FLIP_NONE, (b2.bit_of(7, 6),)), (F, st.FLIP_NONE, (NEXT, X))])
        got, why = b3.read(block)
        self.assertIsNone(why)
        self.assertEqual((got["form"], got["fars"], got["places"], got["named"], got["other"]),
                         (3, [F, F + 3], [place(UP_BIT)], [place(UP_BIT), place(NEXT)], [place(X), (F + 3, 7, 0x60)]))
        self.assertEqual(got["entries"], [(F, UP_BIT), (F + 3, st.FLIP_NONE), (F, st.FLIP_NONE)])
        self.assertEqual(got["names"], [(UP_BIT, X), (b2.bit_of(7, 6),), (NEXT, X)])
        self.assertEqual(got["sent_other"], [(X,), (b2.bit_of(7, 6),), (X,)])
        self.assertEqual(b3.with_other([0] * b2.DATA_WORDS, (X, Z))[7], 1 << 5)
        self.assertEqual(b3.with_other([0] * b2.DATA_WORDS, (X, Z))[b2.second(9)], 1 << 2)

    def test_what_the_prober_refuses_is_refused(self):
        good = blk(flip=UP_BIT, names=(X, OTHER), other=(X,), named=(OTHER,))
        self.assertIsNone(b3.read(good)[1])
        for change, why in (({0: b2.WBLK2_MAGIC}, "mark"), ({1: 0}, "counts"), ({1: 5}, "counts"), ({N_PLACES: 25}, "counts"), ({N_ENTRIES: 0}, "counts"),
                            ({N_ENTRIES: 2}, "words"), ({3: F}, "holds words"), ({PLACES + 9: 1}, "holds words"), ({PLACES: F + 1}, "no address"),
                            ({PLACES + 4: b3.WP_OTHER | b2.WP_NAMED | 3}, "two kinds"), ({PLACES + 4: 0x400 | 3}, "no word"), ({PLACES + 4: b2.WP_NAMED | 202}, "no word"),
                            ({ENTRIES: F + 1}, "does not name"), ({ENTRIES + 1: X}, "no place of the block allows"), ({ENTRIES + 3: X}, "each once"),
                            ({ENTRIES + 4: Y}, "no place of the block lets be named")):
            b = list(good)
            for k, v in change.items():
                b[k] = v
            got, said = b3.read(b)
            self.assertIsNone(got, change)
            self.assertIn(why, said, change)
        both = b3.write_block([F], [], [place(Y)], [place(X)], [(F, st.FLIP_NONE, (X,))])
        both[PLACES + 1], both[PLACES + 2] = b2.WP_NAMED | 7, 1 << 5
        self.assertIn("both kinds", b3.read(both)[1])
        undone = b3.write_block([F], [place(X)], [], [place(X)], [(F, X, ())])
        undone[ENTRIES + 2] = X
        self.assertIn("undo one another", b3.read(undone)[1])
        self.assertIn("not a list of words", b3.read(good[:-1] + [-1])[1])
        self.assertIn("not a list of words", b3.read(good[:-1] + [True])[1])

    def test_what_cannot_be_made(self):
        for args, why in ((([F], [], [], [], []), "no write"), (([], [], [], [], [(F, st.FLIP_NONE, ())]), "one to"), (([F, F], [], [], [], [(F, st.FLIP_NONE, ())]), "each once"),
                          (([F], [(F, w, 1) for w in range(25)], [], [], [(F, st.FLIP_NONE, ())]), "at most"),
                          (([F], [], [], [], [(F, st.FLIP_NONE, ())] * 129), "at most"),
                          (([F], [], [], [(F + 1, 7, 1)], [(F, st.FLIP_NONE, ())]), "no place of an address"), (([F], [], [], [(F, 202, 1)], [(F, st.FLIP_NONE, ())]), "no place of an address"),
                          (([F], [], [], [(F, 7, 0)], [(F, st.FLIP_NONE, ())]), "no place of an address"), (([F], [], [], [(F, True, 1)], [(F, st.FLIP_NONE, ())]), "no place of an address"),
                          (([F], [], [], [(F, 7, 1), (F, 7, 2)], [(F, st.FLIP_NONE, ())]), "two places of one kind"),
                          (([F], [], [], [place(X)], [(F + 1, st.FLIP_NONE, ())]), "does not name"), (([F], [], [], [place(X)], [(F, X, ())]), "no place of the block allows"),
                          (([F], [], [], [place(X)], [(F, st.FLIP_NONE, (X, X))]), "each once"), (([F], [], [], [place(X)], [(F, st.FLIP_NONE, (Y,))]), "lets be named"),
                          (([F], [], [place(X)], [place(X)], [(F, st.FLIP_NONE, (X,))]), "both kinds"),
                          (([F], [place(X)], [], [place(X)], [(F, X, (X,))]), "undo one another"),
                          (([F], [], [], [(F, 7, 0xFF), (F, 8, 0xFF)], [(F, st.FLIP_NONE, tuple(b2.bit_of(7, k) for k in range(4)))]), "at most")):
            with self.assertRaises(ValueError, msg=why) as e:
                b3.write_block(*args)
            self.assertIn(why, str(e.exception))


if __name__ == "__main__":
    unittest.main()
