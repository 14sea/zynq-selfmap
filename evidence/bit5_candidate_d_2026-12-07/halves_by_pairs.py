#!/usr/bin/env python3
"""A correction to one count of `after_the_table.py`, question B — docs/s4_plan.md, section 47.

    python3 -B evidence/bit5_candidate_d_2026-12-07/halves_by_pairs.py        (from the tree's root; no board, nothing sent)

`after_the_table.py` asked, of the quiet differences one half of the frames gave the other: is each a difference the
making half "has as it stands", or was it given only by combining? It took "as it stands" to be the differences of a
frame's quiet contents from that frame's *first* quiet content — the ones D is made from. But a difference between any
two quiet contents of one frame stands in the stored runs just as much, and which content is first is an accident of
the order. A reader of the scripts found it (2026-12-07) and counted again; this script is that count, stored.

It writes `halves_by_pairs.json` beside itself. A script and its record, as the others here: no tests, no mutants.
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

spec = importlib.util.spec_from_file_location("candidate_d", HERE / "candidate_d.py")
cd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cd)


def main() -> int:
    table = json.loads((FIRST / "table.json").read_text())
    runs, rows, hashes = table["runs"], table["reads"], table["contents"]
    quiet = {(f, c) for row in rows if not row["raised"] for f, c in zip(row["frames"], row["contents"])}
    used = {c for _, c in quiet}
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
    frames = sorted(quiet_at)
    diffs = {f: [value[c] ^ value[quiet_at[f][0]] for c in quiet_at[f][1:]] for f in frames}
    out = []
    for made_from in (0, 1):
        d = cd.Span(); from_the_first: set[int] = set(); of_any_two: set[int] = set()
        for k, f in enumerate(frames):
            if k % 2 == made_from:
                q = [value[c] for c in quiet_at[f]]
                for v in diffs[f]:
                    d.add(v); from_the_first.add(v)
                for i in range(len(q)):
                    for j in range(i + 1, len(q)):
                        of_any_two.add(q[i] ^ q[j])
        given = a = b = 0
        for k, f in enumerate(frames):
            if k % 2 != made_from:
                for v in diffs[f]:
                    if d.has(v):
                        given += 1; a += v in from_the_first; b += v in of_any_two
        out.append({"made_from_the_frames_at": "even places" if made_from == 0 else "odd places", "quiet_differences_given": given,
                    "of_them_a_difference_from_a_frame_s_first_quiet_content_in_the_making_half": a,
                    "of_them_a_difference_of_any_two_quiet_contents_of_one_frame_in_the_making_half": b, "of_them_given_only_by_combining": given - b})
    (HERE / "halves_by_pairs.json").write_text(json.dumps({"what": "question B of after_the_table.py, counted with every pair of a frame's quiet contents (docs/s4_plan.md, section 47)",
                                                           "halves": out}, indent=1) + "\n")
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
