#!/usr/bin/env python3
"""The write block of stage 10 in its second form — docs/s4_plan.md, sections 63, 68 and 69; prober/sm.h.

The first form (host/s4_1_states.py, `write_block`) is what every run of S4.0 to round 1 of S4.4e was given, and it
is not changed. The second form begins with a mark of its own, and three things in it are other:

  * **A word is counted over the two frames of a write's stream**: 0 to 100 are the frame at the address written,
    101 to 201 the frame the device has after it (`second`). That goes for a place, for a flip and for a name.
  * **A place is of one of two kinds.** A place whose bits may be flipped — as every place of the first form is —
    and a place whose bits may be *named*. Neither allows what the other does: a flip in the second frame is
    allowed only where a place of the first kind lists that word of the second frame.
  * **An entry of the write list names up to three bits of the two frames.** At reading C the prober sets a named
    bit down and does not hold it; every other bit of both frames it holds to what was sent, as it always did. A
    name is taken only where a place of the second kind lists it.

Still one flip a write, of one bit. This file makes such a block from what a run's plan gives, and refuses what the
prober would refuse and a little more (a name twice, a place twice). It works out nothing about a device: no
address, word or bit is written here."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s4_1_states as st  # noqa: E402

WBLK2_MAGIC = 0x32574D53                               # "SMW2"
WP_NAMED = 0x100                                       # in a place's second word: its bits may be named, and not flipped
MAX_NAMES = 3
NAME_NONE = 0xFFFFFFFF
ENTRY_WORDS = 2 + MAX_NAMES                            # the address, the flip, the names
DATA_WORDS = 2 * st.FRAME_WORDS                        # the words of the two frames of a stream: 202


def second(word: int) -> int:
    """A word of the frame after the one written, as the second form counts it."""
    if isinstance(word, bool) or not isinstance(word, int) or not 0 <= word < st.FRAME_WORDS:
        raise ValueError(f"a frame has no word {word!r}")
    return st.FRAME_WORDS + word


def bit_of(word: int, bit: int) -> int:
    """A flip or a name: one bit of the two frames."""
    if isinstance(word, bool) or not isinstance(word, int) or not 0 <= word < DATA_WORDS:
        raise ValueError(f"the two frames of a stream have no word {word!r}")
    if isinstance(bit, bool) or not isinstance(bit, int) or not 0 <= bit < 32:
        raise ValueError(f"a word has no bit {bit!r}")
    return word << 8 | bit


def listed(places: list[tuple[int, int, int]], far: int, what: int) -> bool:
    """Whether a place of the list has the bit `what` — a flip or a name — for the address."""
    word, bit = what >> 8, what & 0xFF
    return word < DATA_WORDS and bit < 32 and any(p[0] == far and p[1] == word and p[2] >> bit & 1 for p in places)


def write_block(fars: list[int], flips: list[tuple[int, int, int]], named: list[tuple[int, int, int]],
                entries: list[tuple[int, int, tuple[int, ...]]]) -> list[int]:
    """The block as the prober takes it. `fars`: the addresses a run may write. `flips` and `named`: the places whose
    bits may be flipped, and those whose bits may be named — each (address, word of the two frames, mask of the
    word's bits). `entries`: the write list, an entry (address, flip, the bits it names)."""
    if not entries:
        raise ValueError("a block of the second form with no write")
    if not 1 <= len(fars) <= st.MAX_WRITE_FARS or len(set(fars)) != len(fars):
        raise ValueError(f"a block names one to {st.MAX_WRITE_FARS} addresses, each once")
    if len(flips) + len(named) > st.MAX_PLACES or len(entries) > st.MAX_WRITES:
        raise ValueError(f"a block has at most {st.MAX_PLACES} places and {st.MAX_WRITES} writes")
    for kind in (flips, named):
        for far, word, mask in kind:
            if far not in fars or isinstance(word, bool) or not 0 <= word < DATA_WORDS or not 0 < mask < 2 ** 32:
                raise ValueError(f"({far:#x}, {word}, {mask:#x}) is no place of an address the block names")
        if len({(far, word) for far, word, _ in kind}) != len(kind):
            raise ValueError("a block has two places of one kind at one word of one address")
    for far, flip, names in entries:
        if far not in fars:
            raise ValueError(f"a write at {far:#010x}, which the block does not name")
        if flip != st.FLIP_NONE and not listed(flips, far, flip):
            raise ValueError(f"a flip {flip:#x} at {far:#010x} that no place of the block allows")
        if len(names) > MAX_NAMES or len(set(names)) != len(names):
            raise ValueError(f"a write names at most {MAX_NAMES} bits, each once")
        for name in names:
            if not listed(named, far, name):
                raise ValueError(f"a name {name:#x} at {far:#010x} that no place of the block lets be named")
    places = [(far, word, mask) for far, word, mask in flips] + [(far, word | WP_NAMED, mask) for far, word, mask in named]
    words = [0] * (st.WB_ENTRIES + ENTRY_WORDS * len(entries))
    words[0], words[1] = WBLK2_MAGIC, len(fars)
    words[st.WB_FARS:st.WB_FARS + len(fars)] = fars
    words[st.WB_N_PLACES] = len(places)
    for i, p in enumerate(places):
        words[st.WB_PLACES + 3 * i:st.WB_PLACES + 3 * i + 3] = list(p)
    words[st.WB_N_ENTRIES] = len(entries)
    for i, (far, flip, names) in enumerate(entries):
        words[st.WB_ENTRIES + ENTRY_WORDS * i:st.WB_ENTRIES + ENTRY_WORDS * (i + 1)] = [far, flip] + list(names) + [NAME_NONE] * (MAX_NAMES - len(names))
    return words


def read(words: list[int]) -> tuple[dict | None, str | None]:
    """A block of the second form from its words, held to its form as the prober holds it: (the block, None) or
    (None, why it cannot be). The envelope is the caller's to hold the addresses to."""
    if any(isinstance(w, bool) or not isinstance(w, int) or not 0 <= w < 1 << 32 for w in words):
        return None, "the write block is not a list of words"
    if len(words) < st.WB_ENTRIES or words[0] != WBLK2_MAGIC:
        return None, "the write block does not begin with the mark of its second form, or is cut short"
    n_fars, n_places, n_entries = words[1], words[st.WB_N_PLACES], words[st.WB_N_ENTRIES]
    if not 1 <= n_fars <= st.MAX_WRITE_FARS or n_places > st.MAX_PLACES or not 1 <= n_entries <= st.MAX_WRITES:
        return None, f"the write block counts {n_fars} addresses, {n_places} places, {n_entries} writes"
    if len(words) != st.WB_ENTRIES + ENTRY_WORDS * n_entries:
        return None, f"the write block has {len(words)} words; in its second form, with {n_entries} writes, it has {st.WB_ENTRIES + ENTRY_WORDS * n_entries}"
    fars = words[st.WB_FARS:st.WB_FARS + n_fars]
    if any(words[st.WB_FARS + n_fars:st.WB_N_PLACES]) or any(words[st.WB_PLACES + 3 * n_places:st.WB_N_ENTRIES]):
        return None, "the write block holds words where it names no address or no place"
    flips: list[tuple[int, int, int]] = []
    named: list[tuple[int, int, int]] = []
    for k in range(n_places):
        far, word, mask = words[st.WB_PLACES + 3 * k:st.WB_PLACES + 3 * k + 3]
        if far not in fars or word & ~(WP_NAMED | 0xFF) or word & 0xFF >= DATA_WORDS:
            return None, f"the write block has a place ({far:#010x}, second word {word:#x}) that is of no address it names, or of no word of the two frames"
        (named if word & WP_NAMED else flips).append((far, word & 0xFF, mask))
    entries: list[tuple[int, int]] = []
    names: list[tuple[int, ...]] = []
    for k in range(n_entries):
        far, flip, *rest = words[st.WB_ENTRIES + ENTRY_WORDS * k:st.WB_ENTRIES + ENTRY_WORDS * (k + 1)]
        if far not in fars:
            return None, f"the write list has a write at {far:#010x}, which the block does not name"
        if flip != st.FLIP_NONE and not listed(flips, far, flip):
            return None, f"the write list has a flip {flip:#x} at {far:#010x} that no place of the block allows"
        for name in rest:
            if name != NAME_NONE and not listed(named, far, name):
                return None, f"the write list has a name {name:#x} at {far:#010x} that no place of the block lets be named"
        entries.append((far, flip))
        names.append(tuple(name for name in rest if name != NAME_NONE))
    return {"form": 2, "fars": fars, "places": flips, "named": named, "entries": entries, "names": names}, None
