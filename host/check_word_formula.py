#!/usr/bin/env python3
"""The map of the check bits of a frame, held to a published formula: a comparison, and no grade (docs/s6_plan.md,
sections 4 and 16).

    check_word_formula.py         holds evidence/check_word_2026-12-17/check_word.json to the formula and prints what
                                  comes of it as JSON

**The map** is what the device showed: for each place of a frame the word of thirteen bits it adds to bits 0 to 12 of
word 50, solved from frames that were read back (host/check_word.py).

**The formula** is not this project's. It is the error-correcting code of a frame of this family as the tools of
Project X-Ray have it: `lib/xilinx/xc7series/ecc.cc` of https://github.com/f4pga/prjxray, at the commit named below. It
is written again here in other lines. Each place of a frame has a number; the check of a frame is the sum without
carry of the numbers of its ones, the thirteen places of the check left out; and after the last word bit 12 is turned
over if the twelve bits below it have an odd number of ones.

**The comparison**, fixed before the source was opened: for each place the map has a word for, that word and the word
the formula gives for a frame in which that place alone is set. The same is made with the words of a frame, the bits
of a word and the thirteen bits counted from the other end, alone and together. That is only listed: an agreement
under one of these orders is a difference. The words of the formula at the places the map has none for are listed as
well, and held to nothing.

It ends with 0 if no place differs, with 1 if one does, and with 2 if the map is none as host/check_word.py writes it:
then nothing is compared. It reads the map and nothing else, and it writes nothing.

The source has this notice:

    Copyright (C) 2017-2020  The Project X-Ray Authors.

    Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby
    granted, provided that the above copyright notice and this permission notice appear in all copies.

    THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING
    ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL,
    DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
    WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE
    USE OR PERFORMANCE OF THIS SOFTWARE.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
from check_word import MAP, Check  # noqa: E402

SOURCE = {"project": "Project X-Ray, the tools", "repository": "https://github.com/f4pga/prjxray", "commit": "c9f02d8576042325425824647ab5555b1bc77833",
          "file": "lib/xilinx/xc7series/ecc.cc", "sha256": "74065d7a10b8650d77ad9dca14659a43dba1426673fef3901d0e8b16ebda349a", "licence": "ISC"}
WORDS = 101                                                           # of a frame
CHECK_WORD, CHECK_BITS = 50, 13                                       # where the check lies: the first bits of this word
OWN = range(32 * CHECK_WORD, 32 * CHECK_WORD + CHECK_BITS)            # the places of the check itself, as 32 x word + bit
TURNS = ("the words of a frame", "the bits of a word", "the thirteen bits")
ORDERS = ((0,), (1,), (2,), (0, 1), (0, 2), (1, 2), (0, 1, 2))        # which of them are counted from the other end


# ---------------------------------------------------------------- the formula

def number(word: int, bit: int) -> int:
    """The number of a place of a frame. By the two steps, at word 7 and at word 38, no place has 0x400 or 0x800 in the
    twelve lower bits of its number."""
    return 32 * word + bit + (0x1360 if word > 37 else 0x1340 if word > 6 else 0x1320)


def step(word: int, data: int, check: int) -> int:
    """The check after one more word of the frame."""
    if word == CHECK_WORD:
        data &= -1 << CHECK_BITS                                      # what the check itself reads does not count
    while data:
        one = data & -data
        check ^= number(word, one.bit_length() - 1)
        data ^= one
    if word == WORDS - 1:
        check ^= (check & 0xFFF).bit_count() % 2 << 12
    return check


def formula(frame) -> int:
    """The thirteen bits the formula gives for a frame."""
    if len(frame) != WORDS:
        raise ValueError(f"a frame of {len(frame)} words; it has {WORDS}")
    check = 0
    for word, data in enumerate(frame):
        check = step(word, data, check)
    return check


# ---------------------------------------------------------------- the comparison

def name(place: int) -> str:
    return f"{place // 32}/{place % 32}"


def words_of(stored) -> dict[int, int]:
    """The words of the map by their place, 32 x word + bit. What is no map as host/check_word.py writes it is refused."""
    if not isinstance(stored, dict) or (stored.get("schema"), stored.get("schema_version")) != ("check_word", 1):
        raise ValueError("this is no map of the check word")
    check = Check(stored)                                             # refuses another number of places, and a word at a place of the check
    if (check.word, check.bits) != (CHECK_WORD, CHECK_BITS):
        raise ValueError(f"the map has the check in the first {check.bits} bits of word {check.word}")
    has = {p: c for p, c in enumerate(check.columns) if c is not None}
    if any(c >> CHECK_BITS for c in has.values()):
        raise ValueError("the map has a word of more than thirteen bits")
    if [name(p) for p in range(32 * WORDS) if p not in has and p not in OWN] != stored["places_without_one"]:
        raise ValueError("the places the map has no word for are not those it lists")
    return has


def compare(raw: bytes) -> dict:
    """What comes of the map, given as its file is, and the formula."""
    has = words_of(json.loads(raw))
    gives = [formula([1 << p % 32 if w == p // 32 else 0 for w in range(WORDS)]) for p in range(32 * WORDS)]

    def differ(order: tuple) -> list[int]:
        """The places at which the map does not have the formula's word, with what `order` names counted from the other end."""
        out = []
        for p, word in has.items():
            w, b = divmod(p, 32)
            said = gives[32 * (WORDS - 1 - w if 0 in order else w) + (31 - b if 1 in order else b)]
            if (int(f"{said:0{CHECK_BITS}b}"[::-1], 2) if 2 in order else said) != word:
                out.append(p)
        return out
    differs = differ(())
    return {"schema": "check_word_formula", "schema_version": 1,
            "what": "the map of the check bits of a frame, as the device showed it, held to a published formula: a comparison, and no grade (docs/s6_plan.md, sections 4 and 16)",
            "formula": SOURCE, "map": {"file": str(MAP.relative_to(ROOT)), "sha256": hashlib.sha256(raw).hexdigest()},
            "places_compared": len(has), "agree": len(has) - len(differs), "differ": len(differs),
            "differences": [{"place": name(p), "the_map": f"{has[p]:#06x}", "the_formula": f"{gives[p]:#06x}"} for p in differs],
            "in_another_order": {"what": "the same comparison with something counted from the other end; an agreement here is a difference",
                                 "orders": [{"from_the_other_end": [TURNS[n] for n in order], "agree": len(has) - len(differ(order))} for order in ORDERS]},
            "held_to_nothing": {"places_the_map_has_no_word_for": {name(p): f"{gives[p]:#06x}" for p in range(32 * WORDS) if p not in has and p not in OWN},
                                "places_of_the_check_itself": {name(p): f"{gives[p]:#06x}" for p in OWN}}}


def main(argv: list[str]) -> int:
    try:
        result = compare(MAP.read_bytes())
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"nothing is compared: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1))
    return 1 if result["differ"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
