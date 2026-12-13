"""The write block's second form, on the twin — docs/s4_plan.md, sections 63, 68 and 69; prober/sm.h, prober/sm_core.c.

Round 2 of S4.4e changes what the image may be asked for in two things, both in a block with a mark of its own:

  * an entry of the write list may name up to three bits of the two frames, at which reading C is set down and not
    held; every other bit is held as it always was;
  * a flip may lie in the second frame of the stream, where a place of the block lists that word.

A block of the first form is taken exactly as before (tests/test_prober_s4.py, unchanged). Here: that the second
form says what the first says where nothing new is asked; what is refused before anything is touched; that the one
flip is made where the block allowed it and nowhere else; and that a name is honoured for its own write, its own bit,
and only where a place of the block lists it."""
from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("SELFMAP_NO_BOARD", "1")
import s2_3_states as st9  # noqa: E402
import s4_1_states as st  # noqa: E402
import s4_block2 as b2  # noqa: E402
import test_prober_s4 as T  # noqa: E402
from test_prober_s2_3 import DESIGN, ram_map  # noqa: E402
from test_prober_s4 import AT_DATA, C_W_NOT_AS_SENT, C_W_REFUSED, F, FRAME, REC, S_BAD_PARAMS, S_DONE, S_STOP_PL, S_STOP_WRITE, Run, refused  # noqa: E402

POLL_VAR = 74                                          # of a record: where on the stack the status word of the polling loop lay (recorded, not judged)
N_PLACES, PLACES, N_ENTRIES, ENTRIES = 6, 7, 31, 32    # where the block has them (prober/sm.h)
OTHER, NEXT = b2.bit_of(3, 16), b2.bit_of(b2.second(3), 16)     # the bits the twin's faults `wother` and `wnext` turn over
FULL = 0xFFFFFFFF
MAP = {"entries": [{"address": f"{far:#010x}/{word}/{bit}", "cell": st9.DEPTH * k + a, "inverted": bool(inv)} for a, k, far, word, bit, inv in ram_map()]}
UP = st.the_cell(st.UP, MAP, F)                        # S4.2's cell in the frame written
AFTER = st.the_cell(st.UP, MAP, F + 1)                 # and the cell the same rule gives in the frame after it
UP_BIT, AFTER_BIT = b2.bit_of(UP["word"], UP["bit"]), b2.bit_of(b2.second(AFTER["word"]), AFTER["bit"])


def place(what: int, far: int = F) -> tuple[int, int, int]:
    """The place that lists one bit of the two frames."""
    return far, what >> 8, 1 << (what & 0xFF)


def blk(names=(), flip: int = st.FLIP_NONE, named=None, flips=None, writes: int = 1, fars=(F,)) -> list[int]:
    """A block of the second form: `writes` entries at F, each with the flip and the names; the places that list
    just those, if none are given."""
    return b2.write_block(list(fars), [place(flip)] if flips is None and flip != st.FLIP_NONE else list(flips or []),
                          [place(n) for n in names] if named is None else list(named), [(F, flip, tuple(names))] * writes)


def same_but_for_the_poll_word(a: Run, b: Run) -> bool:
    """Two results the same in every word but the one that says where on the stack a status word lay."""
    return len(a.words) == len(b.words) and all(i >= a.hb and (i - a.hb) % REC == POLL_VAR for i in range(len(a.words)) if a.words[i] != b.words[i])


def reads_only(entries):
    """A list of accesses that holds nothing of what the design reads: every reading set down."""
    return [(st9.A_READ, a, 0) if k == st9.A_EXPECT else (k, a, v) for k, a, v in entries]


class TheSecondFormWhereNothingNewIsAsked(unittest.TestCase):
    def test_a_block_that_says_what_one_of_the_first_form_says_gives_the_same_result(self):
        for kind, block in ((st.LOADED, blk()), (st.UP, blk(flip=UP_BIT, writes=2))):
            with self.subTest(kind=kind):
                first, second = Run(kind), Run(kind, wblk=block)
                self.assertEqual((first.status, second.status, first.written, second.written), (S_DONE, S_DONE, second.written, first.written))
                self.assertEqual(block[0], b2.WBLK2_MAGIC)
                self.assertNotEqual(first.wblk, second.wblk)
                self.assertTrue(same_but_for_the_poll_word(first, second))

    def test_names_add_no_word_to_the_result(self):
        """The prober says nothing of the names: a run whose block names bits, and in which every bit read back is
        what was sent, leaves the result of the run whose block names none."""
        plain = Run(st.UP, wblk=blk(flip=UP_BIT, writes=2))
        naming = Run(st.UP, wblk=blk(names=(OTHER, NEXT, b2.bit_of(7, 0)), flip=UP_BIT, writes=2))
        self.assertEqual((plain.status, naming.status), (S_DONE, S_DONE))
        self.assertTrue(same_but_for_the_poll_word(plain, naming))

    def test_a_bit_that_is_not_named_still_ends_the_run(self):
        for fault in ("wother@1", "wnext@1"):
            for block in (blk(), blk(names=(b2.bit_of(7, 0),))):
                r = Run(fault=fault, wblk=block)
                self.assertEqual((r.status, len(r.written)), (S_STOP_WRITE | C_W_NOT_AS_SENT, 1), fault)


class Refused(unittest.TestCase):
    """What is refused of a block of the second form before anything is touched."""

    def test_the_mark(self):
        b = blk(); b[0] = b2.WBLK2_MAGIC + (1 << 24)
        self.assertTrue(refused(Run(wblk=b)), "a third mark")
        b = T.block() + [0] * 3; b[0] = b2.WBLK2_MAGIC   # a block of the first form under the second's mark: its entry is read as five words
        self.assertTrue(refused(Run(wblk=b)), "the entry's names are 0, 0, 0: bits no place lists")

    def test_a_place(self):
        for word, why in ((b2.DATA_WORDS, "a word the two frames do not have"), (b2.WP_NAMED | b2.DATA_WORDS, "the same, of a place that may be named"),
                          (0x200 | 3, "a bit above the mark"), (0x10000 | 3, "a bit far above it"), (FULL, "all ones")):
            b = blk(names=(OTHER,)); b[PLACES + 1] = word
            self.assertTrue(refused(Run(wblk=b)), why)
        for word in (b2.DATA_WORDS - 1, b2.WP_NAMED | (b2.DATA_WORDS - 1)):
            b = blk(named=[(F, 3, 1)]); b[PLACES + 1] = word
            self.assertEqual(Run(wblk=b).status, S_DONE, "the last word of the second frame is one")
        b = blk(named=[(F + 1, 3, 1)], fars=(F, F + 1)); b[1] = 1
        self.assertTrue(refused(Run(wblk=b)), "a place at an address the block does not name")

    def test_a_flip(self):
        in_second = b2.bit_of(b2.second(3), 5)
        for flip, flips, named, why in (
                (in_second, [], [], "no place"),
                (in_second, [(F, 3, FULL)], [], "the place lists that word of the first frame"),
                (in_second, [], [(F, b2.second(3), FULL)], "the place lists the word for names, not for flips"),
                (in_second, [(F, b2.second(3), FULL & ~(1 << 5))], [], "the place's mask has not the bit"),
                (in_second, [(F + 1, b2.second(3), FULL)], [], "the place is of another address"),
                (b2.bit_of(3, 5), [], [(F, 3, FULL)], "in the first frame too a place for names allows no flip"),
                (b2.DATA_WORDS << 8, [(F, b2.DATA_WORDS - 1, FULL)], [], "a word the two frames do not have"),
                ((b2.second(3) << 8) | 32, [(F, b2.second(3), FULL)], [], "a bit a word does not have"),
                (0x10000 | in_second, [(F, b2.second(3), FULL)], [], "a word far above")):
            b = b2.write_block([F, F + 1], [(F, 0, 1)] if not flips else flips, named, [(F, st.FLIP_NONE, ())])
            if not flips:
                b = b2.write_block([F, F + 1], [], named, [(F, st.FLIP_NONE, ())])
            b[ENTRIES + 1] = flip
            self.assertTrue(refused(Run(wblk=b)), why)
        taken = Run(wblk=blk(flip=in_second))
        self.assertFalse(refused(taken), "where a place lists that word of the second frame the flip is taken")
        self.assertEqual(len(taken.written), 1)
        first_form = T.block(places=((F, 3, FULL),)); first_form[ENTRIES + 1] = in_second
        self.assertTrue(refused(Run(wblk=first_form)), "and a block of the first form has no flip in the second frame")

    def test_a_name(self):
        for name, named, why in (
                (OTHER, [], "no place"),
                (OTHER, [(F, 3, FULL & ~(1 << 16))], "the place's mask has not the bit"),
                (OTHER, [(F, 4, FULL)], "the place lists another word"),
                (OTHER, [(F, b2.second(3), FULL)], "the place lists that word of the other frame"),
                (NEXT, [(F, 3, FULL)], "the same, the other way round"),
                (OTHER, [(F + 1, 3, FULL)], "the place is of another address"),
                (3 << 8 | 32, [(F, 3, FULL)], "a bit a word does not have"),
                (b2.DATA_WORDS << 8, [(F, b2.DATA_WORDS - 1, FULL)], "a word the two frames do not have"),
                (0x10000 | OTHER, [(F, 3, FULL)], "a word far above"),
                (0xFFFFFFFE, [(F, 3, FULL)], "all ones but one")):
            for slot in range(b2.MAX_NAMES):
                b = b2.write_block([F, F + 1], [], named, [(F, st.FLIP_NONE, ())])
                b[ENTRIES + 2 + slot] = name
                self.assertTrue(refused(Run(wblk=b)), f"{why}, as name {slot}")
        b = b2.write_block([F], [(F, 3, FULL)], [], [(F, st.FLIP_NONE, ())])
        b[ENTRIES + 2] = OTHER
        self.assertTrue(refused(Run(wblk=b)), "a place for flips allows no name")
        b = b2.write_block([F], [], [(F, 3, FULL)], [(F, st.FLIP_NONE, ())] * 2)
        b[ENTRIES + b2.ENTRY_WORDS + 4] = b2.bit_of(4, 0)
        self.assertTrue(refused(Run(wblk=b)), "the names of every entry are held, not the first's only")

    def test_the_counts(self):
        most = blk(writes=st.MAX_WRITES)
        self.assertEqual((len(most), Run(wblk=most).status), (ENTRIES + b2.ENTRY_WORDS * st.MAX_WRITES, S_DONE), "128 entries of five words are taken")
        b = most + [F, st.FLIP_NONE] + [b2.NAME_NONE] * b2.MAX_NAMES
        b[N_ENTRIES] = st.MAX_WRITES + 1
        self.assertTrue(refused(Run(wblk=b)), "129 are not")
        b = blk(); b[N_ENTRIES] = 0
        self.assertTrue(refused(Run(wblk=b)), "a block with no entry")
        b = b2.write_block([F, 1], [(F, 3, 1)] * 0 + [(F, w, 1) for w in range(4)], [(F, w, 1) for w in range(4)], [(1, st.FLIP_NONE, ())])
        b[N_PLACES] = st.MAX_PLACES + 1                 # the ninth "place" is (the count of entries, the entry's address, its flip)
        self.assertTrue(refused(Run(wblk=b, w3=0)), "nine places")


class TheOneFlip(unittest.TestCase):
    """A flip in the second frame: made there, and nowhere else; and the bounds hold both frames to it."""

    def setUp(self) -> None:
        self.entries = reads_only(st.accesses(st.UP, DESIGN, AFTER))
        self.block = blk(names=(AFTER_BIT,), flip=AFTER_BIT, writes=2)

    def test_the_stream_is_reading_b_with_the_one_bit_of_the_second_frame_turned_over(self):
        r = Run(entries=self.entries, wblk=self.block)
        self.assertEqual((r.status, len(r.written), r.violations), (S_DONE, 2, []))
        w = r.write_at()
        b = r.rec(w - 1)["frames"]
        data = b[0] + b[1]
        self.assertEqual(len(data), b2.DATA_WORDS)
        sent = list(data)
        sent[AFTER_BIT >> 8] ^= 1 << (AFTER_BIT & 0xFF)
        self.assertEqual(r.rec(w)["stream"], T.stream(F, sent))
        self.assertEqual(r.rec(w)["stream"][AT_DATA:AT_DATA + FRAME], b[0], "the first frame is sent as it was read")

    def test_the_twin_s_two_answers(self):
        """What the twin does with the last frame of a stream (prober/twin_hal.c): by default it is not written, and
        reading C has the second frame as reading B had it — the bit named; with `wpad` it is written. Not named,
        the first ends the run at reading C and the second does not."""
        not_named = b2.write_block([F], [place(AFTER_BIT)], [], [(F, AFTER_BIT, ())] * 2)
        for fault, block, status, writes in (("", self.block, S_DONE, 2), ("", not_named, S_STOP_WRITE | C_W_NOT_AS_SENT, 1),
                                             ("wpad@1,wpad@2", self.block, S_DONE, 2), ("wpad@1,wpad@2", not_named, S_DONE, 2)):
            r = Run(entries=self.entries, wblk=block, fault=fault)
            self.assertEqual((r.status, len(r.written), r.violations), (status, writes, []), (fault, block is self.block))
            w = r.write_at()
            b, c = (r.rec(i)["frames"][1][AFTER["word"]] >> AFTER["bit"] & 1 for i in (w - 1, w + 1))
            self.assertEqual(c, b ^ int(bool(fault)), "the bit after the first stream: turned only where the last frame is written")

    def test_with_the_ram_held_the_design_says_which_answer_it_was(self):
        """S4.2's own list holds what the design reads: with it, a stream that turns the cell in the second frame
        ends at the design's reading where the frame was not written (the list expects the cell turned), and goes
        through where it was."""
        held = st.accesses(st.UP, DESIGN, AFTER)
        self.assertEqual(Run(entries=held, wblk=self.block).status & 0xF00, S_STOP_PL)
        self.assertEqual(Run(entries=held, wblk=self.block, fault="wpad@1,wpad@2").status, S_DONE)

    def test_the_bounds(self):
        """A word of the buffer that is not what was put there: refused before anything is sent, in either frame,
        and at the flip's own word — one bit is turned over there and not two."""
        good = Run(entries=self.entries, wblk=self.block)
        w = good.write_at()
        for i in (AT_DATA, AT_DATA + 60, AT_DATA + FRAME - 1, AT_DATA + FRAME, AT_DATA + (AFTER_BIT >> 8), AT_DATA + b2.DATA_WORDS - 1):
            r = Run(entries=self.entries, wblk=self.block, fault=f"wbuf@{i}")
            self.assertEqual((r.status, r.written, r.rec(w)["code"], r.n_records), (S_STOP_WRITE | C_W_REFUSED, [], C_W_REFUSED, w + 1), f"word {i}")
            self.assertEqual(r.rec(w)["guard"] & 0xFF, 0x24 if i < AT_DATA + FRAME else 0x25, f"word {i}: which frame the bounds found other than read")
            self.assertEqual([j for j in range(T.WORDS) if r.rec(w)["stream"][j] != good.rec(w)["stream"][j]], [i])

    def test_a_flip_of_the_first_frame_in_a_block_of_the_second_form(self):
        r = Run(st.UP, wblk=blk(flip=UP_BIT, writes=2), fault=f"wbuf@{AT_DATA + FRAME + UP['word']}")
        self.assertEqual((r.status, r.written, r.rec(r.write_at())["guard"] & 0xFF), (S_STOP_WRITE | C_W_REFUSED, [], 0x25),
                         "the second frame is held to what was read in every bit, the word of the flip's number too")


class Names(unittest.TestCase):
    """A named bit is set down at reading C and not held: for its own write, its own bit, and where a place lists it."""

    def test_a_named_bit_that_is_not_what_was_sent_does_not_end_the_run(self):
        for fault, names in (("wother@1", (OTHER,)), ("wnext@1", (NEXT,)), ("wother@1,wnext@1", (OTHER, NEXT)), ("wother@1,wnext@1", (NEXT, OTHER, b2.bit_of(9, 9)))):
            r = Run(fault=fault, wblk=blk(names=names))
            self.assertEqual((r.status, len(r.written), r.violations), (S_DONE, 1, []), (fault, names))
            c = r.rec(r.write_at() + 1)["frames"]
            sent = r.rec(r.write_at())["stream"][AT_DATA:AT_DATA + b2.DATA_WORDS]
            differ = sorted(b2.bit_of(i, b) for i in range(b2.DATA_WORDS) for b in range(32) if ((c[0] + c[1])[i] ^ sent[i]) >> b & 1)
            self.assertEqual(differ, sorted(n for n in names if n in (OTHER, NEXT)), "reading C is stored whole, the named bits as they were read")

    def test_only_the_bit_that_is_named(self):
        beside = [b2.bit_of(3, 15), b2.bit_of(3, 17), b2.bit_of(2, 16), b2.bit_of(4, 16), NEXT, b2.bit_of(b2.second(3), 15), b2.bit_of(b2.DATA_WORDS - 1, 16)]
        for name in beside:
            r = Run(fault="wother@1", wblk=blk(names=(name,)))
            self.assertEqual(r.status, S_STOP_WRITE | C_W_NOT_AS_SENT, f"{name:#x} named, and bit 16 of word 3 of the frame written not as sent")
        for name in (OTHER, b2.bit_of(b2.second(3), 17), b2.bit_of(b2.second(2), 16), b2.bit_of(0, 16)):
            self.assertEqual(Run(fault="wnext@1", wblk=blk(names=(name,))).status, S_STOP_WRITE | C_W_NOT_AS_SENT, f"{name:#x} named, the frame after not as sent")

    def test_each_of_the_three_names(self):
        """A write that the device does not take, with a bit of each frame changed beside it: three bits of reading C
        are not what was sent. Named all three, in any order, the run goes on; with any one left out it ends."""
        entries = reads_only(st.accesses(st.UP, DESIGN, UP))
        fault = "wignored@1,wother@1,wnext@1"
        three = (UP_BIT, OTHER, NEXT)
        named = [place(n) for n in three]
        for names in (three, three[::-1], (OTHER, NEXT, UP_BIT)):
            block = b2.write_block([F], [place(UP_BIT)], named, [(F, UP_BIT, names), (F, UP_BIT, ())])
            r = Run(entries=entries, wblk=block, fault=fault)
            self.assertEqual((r.status, len(r.written)), (S_DONE, 2), names)
        for left in range(3):
            names = tuple(n for i, n in enumerate(three) if i != left)
            block = b2.write_block([F], [place(UP_BIT)], named, [(F, UP_BIT, names), (F, UP_BIT, ())])
            r = Run(entries=entries, wblk=block, fault=fault)
            self.assertEqual((r.status, len(r.written)), (S_STOP_WRITE | C_W_NOT_AS_SENT, 1), f"without {three[left]:#x}")

    def test_a_name_in_any_of_the_three_places_of_an_entry(self):
        for slot in range(b2.MAX_NAMES):
            b = blk(named=[place(NEXT)])
            b[ENTRIES + 2 + slot] = NEXT
            self.assertEqual(Run(fault="wnext@1", wblk=b).status, S_DONE, f"name {slot}")

    def test_the_names_of_another_write_are_not_this_one_s(self):
        entries = reads_only(st.accesses(st.UP, DESIGN, UP))
        places = [place(UP_BIT)], [place(NEXT)]
        first_only = b2.write_block([F], *places, [(F, UP_BIT, (NEXT,)), (F, UP_BIT, ())])
        second_only = b2.write_block([F], *places, [(F, UP_BIT, ()), (F, UP_BIT, (NEXT,))])
        for block, fault, status, writes in ((first_only, "wnext@1", S_DONE, 2), (second_only, "wnext@1", S_STOP_WRITE | C_W_NOT_AS_SENT, 1),
                                             (first_only, "wnext@2", S_STOP_WRITE | C_W_NOT_AS_SENT, 2), (second_only, "wnext@2", S_DONE, 2)):
            r = Run(entries=entries, wblk=block, fault=fault)
            self.assertEqual((r.status, len(r.written)), (status, writes), (fault, block is first_only))

    def test_a_name_is_held_to_the_block_s_places_again_when_reading_c_is_compared(self):
        """The block changed after it was held to its form: the first entry's first name reads as the bit the fault
        `wnext` turns over (prober/twin_hal.c, `blkname`). No place lists it, and it is not honoured."""
        for named in ([], [place(OTHER)], [(F, b2.second(3), FULL & ~(1 << 16))]):
            block = b2.write_block([F], [], named, [(F, st.FLIP_NONE, ())])
            self.assertEqual(Run(wblk=block, fault="blkname").status, S_DONE, "with every bit as sent the changed name asks for nothing")
            r = Run(wblk=block, fault="blkname,wnext@1")
            self.assertEqual((r.status, len(r.written)), (S_STOP_WRITE | C_W_NOT_AS_SENT, 1), named)

    def test_in_a_block_of_the_first_form_nothing_is_named(self):
        """Words that would be names, were the block of the second form, stand after a first-form block's entry: they
        are another entry's or nothing, and no bit is let through."""
        b = T.block() + [OTHER, NEXT, OTHER]
        for fault in ("wother@1", "wnext@1"):
            self.assertEqual(Run(wblk=b, fault=fault).status, S_STOP_WRITE | C_W_NOT_AS_SENT, fault)


class UnderTheSanitizers(unittest.TestCase):
    def test_runs_with_a_block_of_the_second_form_touch_no_memory_that_is_not_theirs(self):
        """The twin built with the address and undefined-behaviour sanitizers, through runs with a block of the
        second form — the longest it may be, a flip in the second frame, names honoured and not, and the block
        changed after it was held — must end as the plain twin does."""
        entries = reads_only(st.accesses(st.UP, DESIGN, AFTER))
        runs = {"128 writes": dict(wblk=blk(writes=st.MAX_WRITES)),
                "a flip in the second frame": dict(entries=entries, wblk=blk(names=(AFTER_BIT,), flip=AFTER_BIT, writes=2)),
                "written": dict(entries=entries, wblk=blk(names=(AFTER_BIT,), flip=AFTER_BIT, writes=2), fault="wpad@1,wpad@2"),
                "named": dict(wblk=blk(names=(OTHER, NEXT)), fault="wother@1,wnext@1"),
                "not named": dict(wblk=blk(names=(OTHER,)), fault="wnext@1"),
                "the name changed": dict(wblk=blk(), fault="blkname,wnext@1"),
                "the buffer": dict(entries=entries, wblk=blk(names=(AFTER_BIT,), flip=AFTER_BIT, writes=2), fault=f"wbuf@{AT_DATA + (AFTER_BIT >> 8)}")}

        def seen(r: Run):
            return r.status, r.n_records, r.violations, r.written, [x["code"] for x in r.recs()], r.pl_log()

        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin_asan"], check=True)
        saved = (T.TWIN, os.environ.get("ASAN_OPTIONS"), os.environ.get("UBSAN_OPTIONS"))
        try:
            plain = {name: seen(Run(**q)) for name, q in runs.items()}
            T.TWIN = ROOT / "build" / "prober" / "twin_asan"
            os.environ["ASAN_OPTIONS"] = "detect_stack_use_after_return=1:abort_on_error=0:exitcode=99"
            os.environ["UBSAN_OPTIONS"] = "halt_on_error=1:exitcode=98"
            for name, q in runs.items():
                with self.subTest(run=name):
                    self.assertEqual(seen(Run(**q)), plain[name])
        finally:
            T.TWIN = saved[0]
            for name, value in (("ASAN_OPTIONS", saved[1]), ("UBSAN_OPTIONS", saved[2])):
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value


if __name__ == "__main__":
    unittest.main()
