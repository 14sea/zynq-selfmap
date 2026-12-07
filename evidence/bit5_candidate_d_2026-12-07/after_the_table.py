#!/usr/bin/env python3
"""Three things asked of the stored contents AFTER the table of candidate (d) was read — docs/s4_plan.md, section 45.

    python3 -B evidence/bit5_candidate_d_2026-12-07/after_the_table.py        (from the tree's root; no board, nothing sent)

Nothing here was said beforehand: each question came from reading `table.json` of this directory, and is marked so
wherever its answer is used. A script and its record, as the two before it: no tests, no mutants, read by its writer
only. It writes `after_the_table.json` beside itself.

D is as `candidate_d.py` has it: everything the differences of two quiet contents of a frame give when combined,
over all frames.

  A. The table said D touches every place of a frame but 13, all of them in word 50. Which 13 — and what do the
     stored contents hold there: the quiet ones, and those that raise the bit?
  B. In the test of the halves, D of one half gave some 360 quiet differences of the other. Is each of those simply
     a difference that the making half has too, or did patterns have to be combined to give it?
  C. For the board: every place of a frame has, against D, a remainder — what is left of the single bit when
     everything D can take away is taken. A set of places is in D exactly when their remainders cancel. For the 64
     places of the LUT RAM's cells (S2.3's map; the same 64 in each of its four frames): how many independent
     remainders; and which sets of two, three and four of them cancel — the small patterns (d) says are quiet.
     Over all 3,232 places of a frame: is any single place in D, do any two cancel?
"""
from __future__ import annotations

import collections
import importlib.util
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIRST = ROOT / "evidence" / "bit5_stored_runs_2026-12-07"
FRAME = 101

spec = importlib.util.spec_from_file_location("candidate_d", HERE / "candidate_d.py")
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)


def remainder(span, v: int) -> int:
    """What is left of v when everything the span can take away is taken: the same for any two that differ by a
    pattern of the span, and the remainder of a sum is the sum of the remainders."""
    r = 0
    while v:
        top = v.bit_length() - 1
        b = span.by_top.get(top)
        if b:
            v ^= b
        else:
            r |= 1 << top; v ^= 1 << top
    return r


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
    by_run: dict[int, set[str]] = collections.defaultdict(set)
    for row in rows:
        by_run[row["run"]].update(hashes[c] for c in row["contents"] if c in used)
    words_of: dict[str, bytes] = {}
    for k, wanted in sorted(by_run.items()):
        cd.first.frames_by_hash((ROOT / "evidence" / runs[k]["run"] / "result.bin").read_bytes(), wanted, words_of)
    value = {c: int.from_bytes(words_of[hashes[c]], "big") for c in used}

    quiet_at: dict[int, list[int]] = collections.defaultdict(list)
    for f, c in sorted(quiet):
        quiet_at[f].append(c)
    raising_at: dict[int, list[int]] = collections.defaultdict(list)
    for f, c in sorted(raising):
        raising_at[f].append(c)
    frames = sorted(quiet_at)
    diffs = {f: [value[c] ^ value[quiet_at[f][0]] for c in quiet_at[f][1:]] for f in frames}

    d_all = cd.Span()
    for f in frames:
        for v in diffs[f]:
            d_all.add(v)

    # ---- A. the places D does not touch
    every = 0
    for v in d_all.by_top.values():
        every |= v
    untouched = [(w, b) for w in range(FRAME) for b in range(32) if not every >> cd.place(w, b) & 1]
    mask = 0
    for w, b in untouched:
        mask |= 1 << cd.place(w, b)

    def field(c: int) -> str:
        return "".join(str(value[c] >> cd.place(w, b) & 1) for w, b in untouched)

    quiet_fields = collections.Counter(field(c) for _, c in quiet)
    frames_by_quiet_fields = collections.Counter(len({field(c) for c in quiet_at[f]}) for f in frames)
    raising_same = raising_other = 0
    only_there = []
    for f in sorted(raising_at):
        base = quiet_at[f][0]
        for c in raising_at[f]:
            if field(c) == field(base):
                raising_same += 1
            else:
                raising_other += 1
            if any((value[c] ^ value[q]) & ~mask == 0 for q in quiet_at[f]):
                only_there.append([f"{f:#010x}", c, field(c), sorted({field(q) for q in quiet_at[f] if (value[c] ^ value[q]) & ~mask == 0})])
    a = {"places_d_does_not_touch": [[w, b] for w, b in untouched],
         "what_quiet_contents_hold_there": {"different_values": len(quiet_fields), "the_most_frequent": quiet_fields.most_common(5),
                                            "all_zero": quiet_fields.get("0" * len(untouched), 0), "quiet_contents": sum(quiet_fields.values())},
         "frames_by_how_many_values_their_quiet_contents_hold_there": {str(n): c for n, c in sorted(frames_by_quiet_fields.items())},
         "raising_contents_with_the_value_of_their_frame_s_quiet_contents": raising_same, "raising_contents_with_another_value": raising_other,
         "raising_contents_that_differ_from_a_quiet_content_of_their_frame_in_those_places_only": only_there}

    # ---- B. the halves: given as it stands, or by combining?
    b_out = []
    for made_from in (0, 1):
        d = cd.Span(); as_they_stand = set()
        for k, f in enumerate(frames):
            if k % 2 == made_from:
                for v in diffs[f]:
                    d.add(v); as_they_stand.add(v)
        given = same = 0
        for k, f in enumerate(frames):
            if k % 2 != made_from:
                for v in diffs[f]:
                    if d.has(v):
                        given += 1; same += v in as_they_stand
        b_out.append({"made_from_the_frames_at": "even places" if made_from == 0 else "odd places", "quiet_differences_given": given,
                      "of_them_a_difference_the_making_half_has_as_it_stands": same, "of_them_given_only_by_combining": given - same})

    # ---- C. remainders
    rem = {(w, b): remainder(d_all, 1 << cd.place(w, b)) for w in range(FRAME) for b in range(32)}
    in_d = [[w, b] for (w, b), r in rem.items() if r == 0]
    groups: dict[int, list] = collections.defaultdict(list)
    for p, r in rem.items():
        groups[r].append(p)
    pairs_all = sum(len(g) * (len(g) - 1) // 2 for r, g in groups.items() if r)
    kinds = cd.Span(); n_kinds = sum(kinds.add(r) for r in rem.values())

    ram_map = json.loads((ROOT / "evidence" / "s2_3_17A6_2026-11-23" / "ram_map.json").read_text())
    by_frame: dict[int, dict[tuple[int, int], int]] = collections.defaultdict(dict)
    for e in ram_map["entries"]:
        far, word, bit = e["address"].split("/")
        by_frame[int(far, 16)][(int(word), int(bit))] = e["cell"]
    place_sets = {f: sorted(c) for f, c in by_frame.items()}
    same_places = len({tuple(v) for v in place_sets.values()}) == 1
    f0 = min(by_frame)
    cells_places = place_sets[f0]
    r_of = {p: rem[p] for p in cells_places}
    cell_kinds = cd.Span(); n_cell = sum(cell_kinds.add(r) for r in r_of.values())
    twos = [list(c) for c in itertools.combinations(cells_places, 2) if r_of[c[0]] == r_of[c[1]]]
    pair_sum: dict[int, list] = collections.defaultdict(list)
    for c in itertools.combinations(cells_places, 2):
        pair_sum[r_of[c[0]] ^ r_of[c[1]]].append(c)
    threes = [list(c) + [p] for c in itertools.combinations(cells_places, 2) for p in cells_places
              if p > c[1] and r_of[p] == r_of[c[0]] ^ r_of[c[1]]]
    fours = set()
    for s, ps in pair_sum.items():
        for x, y in itertools.combinations(ps, 2):
            if len({*x, *y}) == 4:
                fours.add(tuple(sorted({*x, *y})))
    fours_sorted = sorted(fours)

    def cells_in(f: int, ps) -> list[int]:
        return sorted(by_frame[f][p] for p in ps)

    c_out = {"single_places_in_d": in_d, "pairs_of_places_whose_remainders_cancel_over_the_whole_frame": pairs_all,
             "independent_remainders_over_the_whole_frame": n_kinds,
             "the_cells_of_the_ram": {"the_same_places_in_each_of_the_four_frames": same_places, "places": [list(p) for p in cells_places],
                                      "independent_remainders": n_cell, "pairs_that_cancel": len(twos), "threes_that_cancel": len(threes),
                                      "fours_that_cancel": len(fours_sorted),
                                      "the_first_fours": [{"places": [list(p) for p in ps], **{f"cells_in_{f:#010x}": cells_in(f, ps) for f in sorted(by_frame)}}
                                                          for ps in fours_sorted[:24]],
                                      "every_four_as_places": [[list(p) for p in ps] for ps in fours_sorted]}}

    (HERE / "after_the_table.json").write_text(json.dumps({"what": "asked after the table of candidate (d) was read (docs/s4_plan.md, section 45)",
                                                           "A_places_d_does_not_touch": a, "B_the_halves": b_out, "C_remainders": c_out}, indent=1) + "\n")
    print(f"written: {len(untouched)} places D does not touch; {len(value)} contents; nothing else is printed before the file is committed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
