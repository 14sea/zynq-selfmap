#!/usr/bin/env python3
"""The check a frame carries of its own content, made from what the device read back — docs/s5_plan.md, section 18.

    check_word.py learn              make the map from the stored runs of S5.1 to S5.3 and print it as JSON
    check_word.py hold [<map>]       hold the map to bit 5 of the status after every read stored since S2.2

Thirteen bits of a frame move with the cells of the LUTs and are no cells: bits 0 to 12 of word 50 (S5.2,
evidence/s5_2_17A6/table.json). S4 had asked whether one check, the same for every frame and adding up without
carry, decides when bit 5 of the status shows after a read (docs/s4_plan.md, section 44, candidate (d)); what was
stored then did not determine such a check. The thirty-three members of s5a do.

**The map.** Each place of a frame but those thirteen has a word of thirteen bits, its *column*; the check of a frame is
the sum of the columns of its ones. Every frame S5.1 to S5.3 stored is an equation: its ones on one side, its thirteen
bits on the other. They are solved over all frames together, whatever their address: that one map holds for all is what
the equations test, since there are many more of them than places. One that contradicts the others ends the program.
A place no stored frame lets be solved for has no column, and nothing is said of a frame in which it is set.

**The syndrome** of a frame is its check as made by the map, against the thirteen bits it holds. Zero: the content is what
the bits say. A frame written by this project keeps the thirteen bits it had, so one bit turned over leaves the
column of its place.

That frames carry check bits is in UG470 (readback CRC, FRAME_ECCE2) and general knowledge. No table of them was
read: every column here comes from frames the device gave. Nothing here judges a run."""
from __future__ import annotations

import json
import struct
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
from s1b0_judge import DATA, FARBLK  # noqa: E402
from s4_judge import FRAME, REC, SEU_ERR  # noqa: E402

TABLE = ROOT / "evidence" / "s5_2_17A6" / "table.json"                # which places are cells
LEARNT_FROM = tuple(ROOT / "evidence" / d for d in ("s5_1_17A6", "s5_2_17A6", "s5_3_17A6"))
MAP = ROOT / "evidence" / "check_word_2026-12-17" / "check_word.json"
PLACES = 32 * FRAME
FIRST_STAGE = 8                                                       # from this stage on a record has the status after its read


def check_places(by_address: dict, cells: set) -> tuple[int, int]:
    """(the word, how many bits from bit 0 on) where the check lies: the places that read differently at one address
    from content to content and are no cells. `by_address`: address -> the contents read there."""
    there = set()
    for far, contents in by_address.items():
        first = contents[0]
        for frame in contents[1:]:
            there |= {(w, b) for w in range(FRAME) if frame[w] != first[w] for b in range(32) if (frame[w] ^ first[w]) >> b & 1 and (far, w, b) not in cells}
    words, bits = {w for w, _ in there}, {b for _, b in there}
    if len(words) != 1 or bits != set(range(len(bits))):
        raise ValueError(f"the bits that move and are no cells are not the first bits of one word: words {sorted(words)}, bits {sorted(bits)}")
    return words.pop(), len(bits)


class Check:
    """The map, as it is stored: {"word", "bits", "columns": a column for each place of a frame, None where there is none}."""

    def __init__(self, stored: dict) -> None:
        self.word, self.bits, columns = stored["word"], stored["bits"], stored["columns"]
        if len(columns) != PLACES:
            raise ValueError(f"a map of {len(columns)} places; a frame has {PLACES}")
        self.columns = [None if c is None else int(c, 16) for c in columns]
        self.mask = (1 << self.bits) - 1
        if any(self.columns[32 * self.word + b] is not None for b in range(self.bits)):
            raise ValueError("the map has a column for a place of the check itself")
        self._syndrome = lru_cache(maxsize=1 << 16)(self._made)

    def _made(self, frame: tuple) -> int | None:
        out = frame[self.word] & self.mask
        for w, x in enumerate(frame):
            if w == self.word:
                x &= ~self.mask
            while x:
                b = x & -x
                column = self.columns[32 * w + b.bit_length() - 1]
                if column is None:
                    return None
                out ^= column
                x ^= b
        return out

    def syndrome(self, frame) -> int | None:
        """Zero where the frame's check is what its content gives; None where the map cannot say."""
        if len(frame) != FRAME:
            raise ValueError(f"a frame of {len(frame)} words")
        return self._syndrome(tuple(frame))

    def raises(self, frames) -> bool | None:
        """Whether a read that delivers these frames is followed by bit 5: True, False, or None where nothing can be said."""
        all_ = [self.syndrome(f) for f in frames]
        return True if any(all_) else None if None in all_ else False


def learn(frames, word: int, bits: int) -> dict:
    """The map from frames, each an equation. An equation that contradicts the ones before it is refused."""
    mask = (1 << bits) - 1
    basis: dict[int, tuple[int, int]] = {}                             # the highest place of a row -> (its places, their sum)

    def down(v: int, c: int) -> tuple[int, int]:
        while v:
            row = basis.get(v.bit_length() - 1)
            if row is None:
                break
            v ^= row[0]; c ^= row[1]
        return v, c

    made = followed = 0
    for frame in dict.fromkeys(tuple(f) for f in frames):              # a content counts once, at however many addresses it was read
        content = sum((x & ~mask if w == word else x) << 32 * w for w, x in enumerate(frame))
        v, c = down(content, frame[word] & mask)
        if v:
            basis[v.bit_length() - 1] = (v, c); made += 1
        elif c:
            raise ValueError("a stored frame contradicts the others: no one check that adds up holds for all of them")
        else:
            followed += 1
    columns: list[str | None] = []
    for p in range(PLACES):
        v, c = down(1 << p, 0)
        columns.append(None if v else f"{c:#06x}")
    return {"word": word, "bits": bits, "contents": made + followed, "that_made_the_map": made, "that_had_to_follow": followed, "columns": columns}


def stored_frames(directories=LEARNT_FROM) -> dict:
    """Every frame of the stored runs of S5.1 to S5.3: address -> the contents read there, each once."""
    import s5_judge
    out: dict[int, dict] = {}
    for d in directories:
        for run in sorted(p for p in d.glob("run??") if p.is_dir()):
            if json.loads((run / "run.json").read_text()).get("verdict") != "PASS":
                raise ValueError(f"{run} is no passing run")
            for far, frame in s5_judge.frames(words_of(run / "result.bin")).items():
                out.setdefault(far, {})[tuple(frame)] = None
    return {far: list(contents) for far, contents in out.items()}


def words_of(path: Path) -> list[int]:
    raw = path.read_bytes()
    if len(raw) % 4:
        raise ValueError(f"{path} is not a whole number of words")
    return list(struct.unpack("<%dI" % (len(raw) // 4), raw))


def described(m: dict) -> dict:
    """What can be said of the map from the map."""
    have = {p: int(c, 16) for p, c in enumerate(m["columns"]) if c is not None}
    own = set(range(32 * m["word"], 32 * m["word"] + m["bits"]))
    return {"places_with_a_column": len(have), "places_without_one": [f"{p // 32}/{p % 32}" for p in range(PLACES) if p not in have and p not in own],
            "different_columns": len(set(have.values())), "columns_with_an_odd_number_of_ones": sum(c.bit_count() & 1 for c in have.values()),
            "columns_with_one_one": sum(c.bit_count() == 1 for c in have.values())}


def reads_of(words: list[int]):
    """The reads of frames of block type 0 in a stored result: (the frames, whether bit 5 showed after the record). A
    result of a stage that did not read the status after a read has none."""
    if len(words) < 64 or words[34] < FIRST_STAGE or words[7] + REC * words[3] != len(words):
        return
    for i in range(words[3]):
        r = words[words[7] + REC * i: words[7] + REC * (i + 1)]
        if r[1] or r[2] or not 1 <= r[14] <= 3 or 0x200 <= r[15] < 0x400 or r[15] >= 0x403 or r[0] >> 23 & 7:
            continue                                                  # the reference frame, a read that failed, a register, a write, another block type
        yield [tuple(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)]) for j in range(r[14])], bool(r[FARBLK + 7] & SEU_ERR)


def hold(check: Check, evidence: Path = ROOT / "evidence") -> dict:
    """Every stored read against the map: what it says of bit 5, and whether the bit showed."""
    by: dict[str, Counter] = {}
    runs = 0
    for path in sorted(evidence.rglob("result.bin")):
        if not (path.parent / "verdict.json").is_file():
            continue
        c = Counter((check.raises(frames), shown) for frames, shown in reads_of(words_of(path)))
        if c:
            runs += 1
            by.setdefault(path.relative_to(evidence).parts[0], Counter()).update(c)
    every = sum(by.values(), Counter())
    name = {(True, True): "said_and_shown", (False, False): "said_not_and_not_shown", (True, False): "said_and_not_shown", (False, True): "said_not_and_shown",
            (None, True): "nothing_said_and_shown", (None, False): "nothing_said_and_not_shown"}
    return {"runs": runs, "reads": sum(every.values()), **{n: every[k] for k, n in name.items()}, "by_step": {d: {n: c[k] for k, n in name.items() if c[k]} for d, c in by.items()}}


def stored_map() -> Check:
    return Check(json.loads(MAP.read_text()))


def main(argv: list[str]) -> int:
    if argv[1:] == ["learn"]:
        cells = {(int(far, 16), w, b) for lut in json.loads(TABLE.read_text())["luts"] for far, w, b in lut["places"]}
        read = stored_frames()
        m = learn((f for contents in read.values() for f in contents), *check_places(read, cells))
        head = {"schema": "check_word", "schema_version": 1, "label": "half-open", "what": "for each place of a frame (32 x word + bit) the word it adds to the check the "
                "frame carries of its content, solved from frames the device read back", "from": [str(d.relative_to(ROOT)) for d in LEARNT_FROM]}
        print(json.dumps({**head, **{k: v for k, v in m.items() if k != "columns"}, **described(m), "columns": m["columns"]}, indent=1))
        return 0
    if argv[1:2] == ["hold"] and len(argv) <= 3:
        print(json.dumps(hold(Check(json.loads((Path(argv[2]) if len(argv) == 3 else MAP).read_text()))), indent=1))
        return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
