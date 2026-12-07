#!/usr/bin/env python3
"""Candidate (d) for bit 5 of the status, held against the stored contents — docs/s4_plan.md, section 44.

    python3 -B evidence/bit5_candidate_d_2026-12-07/candidate_d.py        (from the tree's root; no board, nothing sent)

A script and its record, as the one of section 43: no tests, no mutants, read by its writer only. It writes
`table.json` and `summary.txt` beside itself.

It takes from `evidence/bit5_stored_runs_2026-12-07/table.json` every read, and says of a content of a frame, as
that script did: *quiet* if some read that took it in did not raise the bit; *raising* if it is the one frame not
known quiet of a read that did. The words of each content are looked up in the runs' raw words by its hash, with
that script's own function. Its one built-in check: every content it uses was found.

(d): one check, the same for every frame — each place of a frame has a short word, and a content is quiet when the
words of its set bits cancel to what the frame's quiet contents give. Then the difference of two quiet contents of
a frame is a pattern that changes nothing; D is everything such patterns give when combined (sums, bit by bit, of
any of them); and no raising content differs from a quiet content of its frame by a pattern of D.

What is counted is what section 44 said beforehand:
  1. D from all frames: how many independent patterns, which words of a frame it touches;
  2. every raising content's difference from a quiet content of its frame: in D or not;
  3. the same against the frame's own quiet contents only;
  4. the power: D from one half of the frames (even or odd place in the order of addresses) asked of the other half;
  5. for the board: differences of quiet contents lying wholly in the cells S2.3's map has in a frame.

It reads no bitstream, no database and no report of the vendor's tools.
"""
from __future__ import annotations

import collections
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIRST = ROOT / "evidence" / "bit5_stored_runs_2026-12-07"
FRAME = 101

spec = importlib.util.spec_from_file_location("bit5_table", FIRST / "bit5_table.py")
first = importlib.util.module_from_spec(spec)
spec.loader.exec_module(first)


class Span:
    """Everything a set of patterns gives when combined: the patterns as integers, kept reduced by their top bit."""

    def __init__(self) -> None:
        self.by_top: dict[int, int] = {}

    def left(self, v: int) -> int:
        while v:
            top = v.bit_length() - 1
            if top not in self.by_top:
                return v
            v ^= self.by_top[top]
        return 0

    def add(self, v: int) -> bool:
        v = self.left(v)
        if v:
            self.by_top[v.bit_length() - 1] = v
        return bool(v)

    def has(self, v: int) -> bool:
        return self.left(v) == 0

    def __len__(self) -> int:
        return len(self.by_top)


def place(word: int, bit: int) -> int:
    """The bit of the integer that stands for (word, bit) of a frame; bit 31 is a word's most significant."""
    return (FRAME - 1 - word) * 32 + bit


def places_of(v: int) -> list[tuple[int, int]]:
    out = []
    while v:
        low = v & -v
        k = low.bit_length() - 1
        out.append((FRAME - 1 - k // 32, k % 32))
        v ^= low
    return sorted(out)


def main() -> int:
    table = json.loads((FIRST / "table.json").read_text())
    runs, rows, hashes = table["runs"], table["reads"], table["contents"]

    quiet = {(f, c) for row in rows if not row["raised"] for f, c in zip(row["frames"], row["contents"])}
    raising: set[tuple[int, int]] = set()
    for row in rows:
        if row["raised"]:
            cands = [(f, c) for f, c in zip(row["frames"], row["contents"]) if (f, c) not in quiet]
            if len(cands) == 1:
                raising.add(cands[0])
    used = {c for _, c in quiet | raising}

    # ---- the words of every content used, from the raw words of the runs, by its hash
    by_run: dict[int, set[str]] = collections.defaultdict(set)
    for row in rows:
        by_run[row["run"]].update(hashes[c] for c in row["contents"] if c in used)
    words_of: dict[str, bytes] = {}
    for k, wanted in sorted(by_run.items()):
        first.frames_by_hash((ROOT / "evidence" / runs[k]["run"] / "result.bin").read_bytes(), wanted, words_of)
    not_found = sorted(c for c in used if hashes[c] not in words_of)
    value = {c: int.from_bytes(words_of[hashes[c]], "big") for c in used if hashes[c] in words_of}

    quiet_at: dict[int, list[int]] = collections.defaultdict(list)
    for f, c in sorted(quiet):
        quiet_at[f].append(c)
    raising_at: dict[int, list[int]] = collections.defaultdict(list)
    for f, c in sorted(raising):
        raising_at[f].append(c)
    frames = sorted(quiet_at)

    def quiet_differences(f: int) -> list[int]:
        q = quiet_at[f]
        return [value[c] ^ value[q[0]] for c in q[1:]]

    def raising_differences(f: int) -> list[tuple[int, int]]:
        q = quiet_at.get(f)
        return [(c, value[c] ^ value[q[0]]) for c in raising_at.get(f, [])] if q else []

    # ---- 1. D from all frames
    d_all = Span()
    patterns = 0
    for f in frames:
        for v in quiet_differences(f):
            patterns += 1; d_all.add(v)
    every = 0
    for v in d_all.by_top.values():
        every |= v
    bits_by_word = collections.Counter(w for w, _ in places_of(every))

    # ---- 2. every raising content's difference from a quiet content of its frame: in D?
    in_d, asked, no_quiet = [], 0, 0
    for f in sorted(raising_at):
        if f not in quiet_at:
            no_quiet += len(raising_at[f]); continue
        for c, v in raising_differences(f):
            asked += 1
            if d_all.has(v):
                in_d.append([f"{f:#010x}", c, len(places_of(v))])

    # ---- 3. the same against the frame's own quiet contents only
    own_in, own_asked, own_frames = [], 0, 0
    for f in sorted(raising_at):
        if len(quiet_at.get(f, [])) < 2:
            continue
        own_frames += 1
        own = Span()
        for v in quiet_differences(f):
            own.add(v)
        for c, v in raising_differences(f):
            own_asked += 1
            if own.has(v):
                own_in.append([f"{f:#010x}", c, len(places_of(v))])

    # ---- 4. the power: D from one half of the frames, asked of the other
    halves = []
    for made_from in (0, 1):
        d = Span()
        for k, f in enumerate(frames):
            if k % 2 == made_from:
                for v in quiet_differences(f):
                    d.add(v)
        q_asked = q_given = r_asked = r_given = 0
        given_frames = collections.Counter()
        for k, f in enumerate(frames):
            if k % 2 != made_from:
                for v in quiet_differences(f):
                    q_asked += 1
                    if d.has(v):
                        q_given += 1; given_frames[f] += 1
                for _, v in raising_differences(f):
                    r_asked += 1; r_given += d.has(v)
        halves.append({"made_from_the_frames_at": "even places" if made_from == 0 else "odd places", "independent_patterns": len(d),
                       "quiet_differences_of_the_other_half": q_asked, "quiet_given": q_given, "frames_with_a_quiet_one_given": len(given_frames),
                       "raising_differences_of_the_other_half": r_asked, "raising_given": r_given})

    # ---- 5. for the board: differences of quiet contents wholly within the cells S2.3's map has in a frame
    ram_map = json.loads((ROOT / "evidence" / "s2_3_17A6_2026-11-23" / "ram_map.json").read_text())
    cells: dict[int, dict[int, int]] = collections.defaultdict(dict)       # frame -> place bit -> cell
    for e in ram_map["entries"]:
        far, word, bit = e["address"].split("/")
        cells[int(far, 16)][place(int(word), int(bit))] = e["cell"]
    board = []
    for f in sorted(cells):
        mask = 0
        for p in cells[f]:
            mask |= 1 << p
        q = quiet_at.get(f, [])
        seen: dict[int, int] = {}
        for i in range(len(q)):
            for j in range(i + 1, len(q)):
                v = value[q[i]] ^ value[q[j]]
                if v and v & ~mask == 0:
                    seen[v] = seen.get(v, 0) + 1
        by_bits = collections.Counter(v.bit_count() for v in seen)
        smallest = sorted(seen, key=lambda v: (v.bit_count(), v))[:12]
        in_span = Span()
        for v in seen:
            in_span.add(v)
        board.append({"frame": f"{f:#010x}", "cells_in_the_map": len(cells[f]), "quiet_contents": len(q), "patterns_seen_quiet_within_the_cells": len(seen),
                      "independent": len(in_span), "by_bits": {str(n): c for n, c in sorted(by_bits.items())},
                      "the_smallest": [{"bits": v.bit_count(), "cells": sorted(cells[f][p] for p in cells[f] if v >> p & 1)} for v in smallest]})

    out = {"what": "candidate (d) for bit 5 against the stored contents (docs/s4_plan.md, section 44)",
           "contents_used": len(used), "contents_not_found_in_the_raw_words": not_found,
           "quiet_contents": len(quiet), "raising_contents": len(raising), "frames_with_a_quiet_content": len(frames),
           "d_from_all_frames": {"quiet_differences_put_in": patterns, "independent_patterns": len(d_all), "words_it_touches": len(bits_by_word),
                                 "places_it_touches": sum(bits_by_word.values()), "places_by_word": {str(w): c for w, c in sorted(bits_by_word.items())}},
           "raising_differences_against_d": {"asked": asked, "in_d": len(in_d), "those_in_d": in_d, "raising_contents_of_frames_with_no_quiet_content": no_quiet},
           "raising_differences_against_the_frame_s_own": {"frames": own_frames, "asked": own_asked, "in_it": len(own_in), "those_in_it": own_in},
           "halves": halves, "for_the_board": board}
    (HERE / "table.json").write_text(json.dumps(out, indent=1) + "\n")
    s = [f"contents used {len(used)}, not found {len(not_found)}; quiet {len(quiet)}, raising {len(raising)}, frames with a quiet content {len(frames)}",
         f"1. D from all frames: {patterns} quiet differences, {len(d_all)} independent; touches {sum(bits_by_word.values())} places in {len(bits_by_word)} words",
         f"2. raising differences asked {asked}, in D {len(in_d)} (raising contents of frames with no quiet content: {no_quiet})",
         f"3. against the frame's own quiet contents: {own_frames} frames, asked {own_asked}, in it {len(own_in)}"]
    s += [f"4. {h}" for h in halves]
    s += [f"5. {b['frame']}: {b['patterns_seen_quiet_within_the_cells']} patterns seen quiet within the map's cells, {b['independent']} independent, by bits {b['by_bits']}" for b in board]
    (HERE / "summary.txt").write_text("\n".join(s) + "\n")
    print(f"the built-in check: {len(used)} contents used, {len(not_found)} not found in the raw words —", "nothing amiss" if not not_found else "AMISS")
    return 0 if not not_found else 1


if __name__ == "__main__":
    sys.exit(main())
