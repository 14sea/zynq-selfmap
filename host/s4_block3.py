#!/usr/bin/env python3
"""The write block of stage 10 in its third form — docs/bram_plan.md, sections 48.3, 51.2 and 53; prober/sm.h.

The first form (host/s4_1_states.py) and the second (host/s4_block2.py) are what every run until BRAM.13 was given, and
neither is changed. The third form begins with a mark of its own. It is the second form with two things other:

  * **Twenty-four places** where the second form has eight; the write list stands behind them.
  * **A third kind of place**: a place whose bits an entry may name *to be sent as the other value than reading B has*.
    Like a bit named in a place of the second kind it is set down at reading C and not held.

An entry is what it is in the second form: the address, one flip or none, up to three names. What a name means is said
by the place that lists its bit: in a place of the second kind the bit is sent as it was read; in a place of the third
kind it is sent as the other value. A bit that places of both kinds list cannot be named. An entry cannot name a bit
twice, and cannot name, to be sent other, the bit of its own flip: the two would undo one another.

So of the 202 words of the two frames a write may send other than reading B has them the one bit of its flip and at
most three bits more — and only in a run whose word of what it may write has the bit for it (`PL_WRITE_OTHER`), which
the prober takes in stage 10 with a block of this form and nowhere else.

This file makes such a block from what a run's plan gives and reads one back, refusing what the prober refuses and a
little more (a place twice). It works out nothing about a device: no address, word or bit is written here."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s4_1_states as st  # noqa: E402
from s4_block2 import DATA_WORDS, ENTRY_WORDS, MAX_NAMES, NAME_NONE, WP_NAMED, listed  # noqa: E402,F401

WBLK3_MAGIC = 0x33574D53                               # "SMW3"
WP_OTHER = 0x200                                       # in a place's second word: its bits may be named to be sent other than they read
MAX_PLACES = 24
WB_N_ENTRIES = st.WB_PLACES + 3 * MAX_PLACES           # 79: how many entries
WB_ENTRIES = WB_N_ENTRIES + 1                          # 80: the write list
WORDS_MAX = WB_ENTRIES + ENTRY_WORDS * st.MAX_WRITES   # 720
PL_WRITE_OTHER = 1 << 31                               # in the run's word of what it may write: a bit may be sent other than it reads


def kind_of(named: list[tuple[int, int, int]], other: list[tuple[int, int, int]], far: int, name: int) -> int:
    """As what a bit may be named at an address: 0 not at all, WP_NAMED sent as read, WP_OTHER sent as the other value.
    Not at all where places of both kinds list it: the block would not say which."""
    a, b = listed(named, far, name), listed(other, far, name)
    return 0 if a == b else WP_NAMED if a else WP_OTHER


def entry_problem(far: int, flip: int, names: tuple[int, ...], flips, named, other, fars) -> str | None:
    """Why an entry of the write list cannot be, or None."""
    if far not in fars:
        return f"a write at {far:#010x}, which the block does not name"
    if flip != st.FLIP_NONE and not listed(flips, far, flip):
        return f"a flip {flip:#x} at {far:#010x} that no place of the block allows"
    if len(names) > MAX_NAMES or len(set(names)) != len(names):
        return f"a write names at most {MAX_NAMES} bits, each once"
    for name in names:
        kind = kind_of(named, other, far, name)
        if not kind:
            return f"a name {name:#x} at {far:#010x} that no place of the block lets be named, or that places of both kinds list"
        if kind == WP_OTHER and name == flip:
            return f"the bit {name:#x} at {far:#010x} is the write's flip and is named to be sent other: the two undo one another"
    return None


def write_block(fars: list[int], flips: list[tuple[int, int, int]], named: list[tuple[int, int, int]], other: list[tuple[int, int, int]],
                entries: list[tuple[int, int, tuple[int, ...]]]) -> list[int]:
    """The block as the prober takes it. `fars`: the addresses a run may write. `flips`, `named` and `other`: the places
    whose bits may be flipped, those whose bits may be named and are sent as read, those whose bits may be named and
    are sent as the other value — each (address, word of the two frames, mask of the word's bits). `entries`: the write
    list, an entry (address, flip, the bits it names)."""
    if not entries:
        raise ValueError("a block of the third form with no write")
    if not 1 <= len(fars) <= st.MAX_WRITE_FARS or len(set(fars)) != len(fars):
        raise ValueError(f"a block names one to {st.MAX_WRITE_FARS} addresses, each once")
    if len(flips) + len(named) + len(other) > MAX_PLACES or len(entries) > st.MAX_WRITES:
        raise ValueError(f"a block of the third form has at most {MAX_PLACES} places and {st.MAX_WRITES} writes")
    for kind in (flips, named, other):
        for far, word, mask in kind:
            if far not in fars or isinstance(word, bool) or not isinstance(word, int) or not 0 <= word < DATA_WORDS or not 0 < mask < 2 ** 32:
                raise ValueError(f"({far:#x}, {word}, {mask:#x}) is no place of an address the block names")
        if len({(far, word) for far, word, _ in kind}) != len(kind):
            raise ValueError("a block has two places of one kind at one word of one address")
    for far, flip, names in entries:
        why = entry_problem(far, flip, tuple(names), flips, named, other, fars)
        if why:
            raise ValueError(why)
    places = list(flips) + [(far, word | WP_NAMED, mask) for far, word, mask in named] + [(far, word | WP_OTHER, mask) for far, word, mask in other]
    words = [0] * (WB_ENTRIES + ENTRY_WORDS * len(entries))
    words[0], words[1] = WBLK3_MAGIC, len(fars)
    words[st.WB_FARS:st.WB_FARS + len(fars)] = fars
    words[st.WB_N_PLACES] = len(places)
    for i, p in enumerate(places):
        words[st.WB_PLACES + 3 * i:st.WB_PLACES + 3 * i + 3] = list(p)
    words[WB_N_ENTRIES] = len(entries)
    for i, (far, flip, names) in enumerate(entries):
        words[WB_ENTRIES + ENTRY_WORDS * i:WB_ENTRIES + ENTRY_WORDS * (i + 1)] = [far, flip] + list(names) + [NAME_NONE] * (MAX_NAMES - len(names))
    return words


def read(words: list[int]) -> tuple[dict | None, str | None]:
    """A block of the third form from its words, held to its form as the prober holds it: (the block, None) or (None,
    why it cannot be). The envelope, and the run's word of what it may write, are the caller's to hold it to. Of each
    entry the block says the bits it names ("names": every one, which reading C sets down) and those of them that go
    out as the other value than reading B has ("sent_other")."""
    if any(isinstance(w, bool) or not isinstance(w, int) or not 0 <= w < 1 << 32 for w in words):
        return None, "the write block is not a list of words"
    if len(words) < WB_ENTRIES or words[0] != WBLK3_MAGIC:
        return None, "the write block does not begin with the mark of its third form, or is cut short"
    n_fars, n_places, n_entries = words[1], words[st.WB_N_PLACES], words[WB_N_ENTRIES]
    if not 1 <= n_fars <= st.MAX_WRITE_FARS or n_places > MAX_PLACES or not 1 <= n_entries <= st.MAX_WRITES:
        return None, f"the write block counts {n_fars} addresses, {n_places} places, {n_entries} writes"
    if len(words) != WB_ENTRIES + ENTRY_WORDS * n_entries:
        return None, f"the write block has {len(words)} words; in its third form, with {n_entries} writes, it has {WB_ENTRIES + ENTRY_WORDS * n_entries}"
    fars = words[st.WB_FARS:st.WB_FARS + n_fars]
    if any(words[st.WB_FARS + n_fars:st.WB_N_PLACES]) or any(words[st.WB_PLACES + 3 * n_places:WB_N_ENTRIES]):
        return None, "the write block holds words where it names no address or no place"
    flips: list[tuple[int, int, int]] = []
    named: list[tuple[int, int, int]] = []
    other: list[tuple[int, int, int]] = []
    for k in range(n_places):
        far, word, mask = words[st.WB_PLACES + 3 * k:st.WB_PLACES + 3 * k + 3]
        if far not in fars or word & ~(WP_NAMED | WP_OTHER | 0xFF) or word & 0xFF >= DATA_WORDS or (word & WP_NAMED and word & WP_OTHER):
            return None, f"the write block has a place ({far:#010x}, second word {word:#x}) that is of no address it names, of no word of the two frames, or of two kinds"
        (other if word & WP_OTHER else named if word & WP_NAMED else flips).append((far, word & 0xFF, mask))
    entries: list[tuple[int, int]] = []
    names: list[tuple[int, ...]] = []
    sent_other: list[tuple[int, ...]] = []
    for k in range(n_entries):
        far, flip, *rest = words[WB_ENTRIES + ENTRY_WORDS * k:WB_ENTRIES + ENTRY_WORDS * (k + 1)]
        mine = tuple(name for name in rest if name != NAME_NONE)
        why = entry_problem(far, flip, mine, flips, named, other, fars)
        if why:
            return None, f"the write list has {why}"
        entries.append((far, flip))
        names.append(mine)
        sent_other.append(tuple(name for name in mine if kind_of(named, other, far, name) == WP_OTHER))
    return {"form": 3, "fars": fars, "places": flips, "named": named, "other": other, "entries": entries, "names": names, "sent_other": sent_other}, None


def with_other(data: list[int], names: tuple[int, ...]) -> list[int]:
    """The words of the two frames of a stream with the bits `names` — each (word << 8) | bit, counted over the two
    frames — as the other value."""
    out = list(data)
    for name in names:
        out[name >> 8] ^= 1 << (name & 0xFF)
    return out
