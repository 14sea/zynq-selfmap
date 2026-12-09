#!/usr/bin/env python3
"""The four frames of the shift registers and bit 5 of the status, in the stored contents — docs/s4_plan.md, section 49.

    python3 -B evidence/bit5_srl_frames_2026-12-09/srl_frames.py        (from the tree's root; no board, nothing sent)

Section 49 gave these counts from a scratch pass; section 50, point 15, puts the pass on file. A script and its
record, as those of sections 43 to 45: no tests, no mutants, read by its writer only. It writes `srl_frames.json`
and `summary.txt` beside itself. The rule section 49 proposes for bit 5 in these frames does not rest on it: that
rule rests on the stored table and on what a run's own first state reads.

The four frames are those S2.4's map has places in. For each of them, from the table of section 43
(`evidence/bit5_stored_runs_2026-12-07/table.json`):

  A. every content it was read with: how many reads took it in, after how many of them the bit was raised, how
     many ones it has, and what the table makes of it — *quiet* (some read that took it in did not raise the bit),
     *raising* (the one frame not known quiet of a read that did), or neither;
  B. each content against the frame's quiet content with the fewest ones: at how many places it differs, and
     whether the difference is in D (as `candidate_d.py` of section 44 has D: everything the differences of two
     quiet contents of a frame give when combined, over all frames);
  C. for each content whose difference is not in D: whether one, two or three places of a frame give the same
     remainder against D — is the content within three places of something D calls quiet;
  D. the places of the words S2.4's map has places in: how many independent remainders, and which sets of two,
     three and four of them cancel.

It reads no bitstream, no database and no report of the vendor's tools.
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
SECOND = ROOT / "evidence" / "bit5_candidate_d_2026-12-07"
SRL_MAP = ROOT / "evidence" / "s2_4b_17A6_2026-11-23" / "srl_map.json"
FRAME = 101


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


first = load("bit5_table", FIRST / "bit5_table.py")
cd = load("candidate_d", SECOND / "candidate_d.py")


def remainder(span, v: int) -> int:
    """What is left of v when everything the span can take away is taken (as `after_the_table.py` has it)."""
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
    entries = json.loads(SRL_MAP.read_text())["entries"]
    frames = sorted({int(e["address"].split("/")[0], 16) for e in entries})
    words_with_places = sorted({int(e["address"].split("/")[1]) for e in entries})

    quiet = {(f, c) for row in rows if not row["raised"] for f, c in zip(row["frames"], row["contents"])}
    raising: set[tuple[int, int]] = set()
    for row in rows:
        if row["raised"]:
            left = [(f, c) for f, c in zip(row["frames"], row["contents"]) if (f, c) not in quiet]
            if len(left) == 1:
                raising.add(left[0])

    seen: dict = collections.defaultdict(lambda: {"reads": 0, "raised": 0, "stages": collections.Counter(), "designs": set()})
    for row in rows:
        for f, c in zip(row["frames"], row["contents"]):
            if f in frames:
                s = seen[(f, c)]
                s["reads"] += 1; s["raised"] += int(row["raised"])
                s["stages"][runs[row["run"]]["stage"]] += 1; s["designs"].add(runs[row["run"]]["design_id"])

    used = {c for _, c in quiet} | {c for _, c in seen}
    by_run: dict = collections.defaultdict(set)
    for row in rows:
        by_run[row["run"]].update(hashes[c] for c in row["contents"] if c in used)
    words: dict = {}
    for k, wanted in sorted(by_run.items()):
        first.frames_by_hash((ROOT / "evidence" / runs[k]["run"] / "result.bin").read_bytes(), wanted, words)
    missing = [c for c in used if hashes[c] not in words]
    if missing:
        print(f"{len(missing)} content(s) were not found in the raw words by their hash: nothing is written"); return 1
    value = {c: int.from_bytes(words[hashes[c]], "big") for c in used}

    quiet_at: dict = collections.defaultdict(list)
    for f, c in sorted(quiet):
        quiet_at[f].append(c)
    D = cd.Span()
    for f in sorted(quiet_at):
        q = quiet_at[f]
        for c in q[1:]:
            D.add(value[c] ^ value[q[0]])

    places = [(w, b) for w in range(FRAME) for b in range(32)]
    R = {p: remainder(D, 1 << cd.place(*p)) for p in places}
    single: dict = {}
    for p, r in R.items():
        single.setdefault(r, []).append(p)
    pairs: dict = {}
    for p, q in itertools.combinations(places, 2):
        pairs.setdefault(R[p] ^ R[q], (p, q))             # one pair for each remainder two places give

    def within_three(t: int) -> dict:
        """Whether one, two or three places of a frame give the remainder t."""
        if t == 0:
            return {"places": 0}
        if t in single:
            return {"places": 1, "first": [list(single[t][0])]}
        if t in pairs:
            return {"places": 2, "first": [list(p) for p in pairs[t]]}
        for p in places:
            if t ^ R[p] in pairs:
                return {"places": 3, "first": [list(p)] + [list(q) for q in pairs[t ^ R[p]]]}
        return {"places": None}

    out: dict = {"what": "the frames of the shift registers in the stored contents, for docs/s4_plan.md section 49",
                 "from": [str(FIRST.relative_to(ROOT) / "table.json"), str(SRL_MAP.relative_to(ROOT))],
                 "independent_patterns_in_d": len(D), "frames": {}}
    lines = [f"D: {len(D)} independent patterns", ""]
    for f in frames:
        mine = sorted(((c, s) for (g, c), s in seen.items() if g == f), key=lambda x: (-x[1]["reads"], x[0]))
        known_quiet = sorted((c for c, _ in mine if (f, c) in quiet), key=lambda c: (bin(value[c]).count("1"), c))
        base = known_quiet[0] if known_quiet else None
        rows_out = []
        for c, s in mine:
            row = {"content": c, "sha256": hashes[c], "reads": s["reads"], "reads_with_the_bit_raised": s["raised"], "ones": bin(value[c]).count("1"),
                   "the_table_says": "quiet" if (f, c) in quiet else "raising" if (f, c) in raising else "neither",
                   "stages": dict(sorted(s["stages"].items())), "designs": sorted(s["designs"])}
            if base is not None:
                diff = value[c] ^ value[base]
                there = cd.places_of(diff)
                rem = remainder(D, diff)
                row["against_the_quiet_content_with_fewest_ones"] = {"content": base, "places_that_differ": len(there),
                                                                     "in_words": sorted({w for w, _ in there}), "in_d": rem == 0}
                if rem:
                    row["within_three_places_of_d"] = within_three(rem)
            rows_out.append(row)
        out["frames"][f"{f:#010x}"] = {"contents": len(mine), "quiet": len(known_quiet), "raising": sum(1 for c, _ in mine if (f, c) in raising),
                                      "reads": sum(s["reads"] for _, s in mine), "each": rows_out}
        lines.append(f"{f:#010x}: {len(mine)} content(s) in {sum(s['reads'] for _, s in mine)} read(s); {len(known_quiet)} quiet, "
                     f"{sum(1 for c, _ in mine if (f, c) in raising)} raising")
        for row in rows_out:
            a = row.get("against_the_quiet_content_with_fewest_ones", {})
            near = row.get("within_three_places_of_d")
            lines.append(f"   content {row['content']}: {row['the_table_says']}; {row['reads']} read(s), {row['reads_with_the_bit_raised']} with the bit raised; "
                         f"{row['ones']} ones; {a.get('places_that_differ')} place(s) from quiet content {a.get('content')}, in D: {a.get('in_d')}"
                         + ("" if near is None else f"; within three places of D: {'no' if near['places'] is None else near['places']}")
                         + f"; designs {row['designs']}")
        lines.append("")

    mine_places = [(w, b) for w in words_with_places for b in range(32)]
    span = cd.Span()
    independent = sum(1 for p in mine_places if span.add(R[p]))
    two = [(p, q) for p, q in itertools.combinations(mine_places, 2) if R[p] == R[q]]
    by_pair: dict = collections.defaultdict(list)
    for p, q in itertools.combinations(mine_places, 2):
        by_pair[R[p] ^ R[q]].append((p, q))
    three = sorted({tuple(sorted((p, q, s))) for p in mine_places for q, s in by_pair.get(R[p], []) if p not in (q, s)})
    four: set = set()
    for r, pairs_ in by_pair.items():
        for a, b in itertools.combinations(pairs_, 2):
            if len(set(a) | set(b)) == 4:
                four.add(tuple(sorted(set(a) | set(b))))
    out["places_of_the_words_s2_4_has_places_in"] = {"words": words_with_places, "places": len(mine_places), "independent_remainders": independent,
                                                     "twos_that_cancel": [[list(p) for p in t] for t in two],
                                                     "threes_that_cancel": [[list(p) for p in t] for t in three],
                                                     "fours_that_cancel": [[list(p) for p in t] for t in sorted(four)]}
    lines.append(f"the {len(mine_places)} places of words {words_with_places}: {independent} independent remainders; sets that cancel: "
                 f"{len(two)} of two, {len(three)} of three, {len(four)} of four")
    for t in sorted(four):
        lines.append("   " + " ".join(f"{w}/{b}" for w, b in t))
    (HERE / "srl_frames.json").write_text(json.dumps(out, indent=1) + "\n")
    (HERE / "summary.txt").write_text("\n".join(lines) + "\n")
    print(f"written: {len(frames)} frames, {sum(v['contents'] for v in out['frames'].values())} contents, {len(four)} sets of four")
    return 0


if __name__ == "__main__":
    sys.exit(main())
