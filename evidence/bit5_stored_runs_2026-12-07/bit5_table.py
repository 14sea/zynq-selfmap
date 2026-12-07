#!/usr/bin/env python3
"""What the stored runs have of bit 5 of the status — docs/s4_plan.md, sections 41 and 42.

    python3 -B evidence/bit5_stored_runs_2026-12-07/bit5_table.py        (from the tree's root; no board, nothing sent)

A script and its record, not a program of the suite: it has no tests and no mutants, and nobody but its writer has
read it. It writes `table.json` and `summary.txt` beside itself and prints what its two built-in checks found.

It goes over every stored run whose records have the status read after the record (S2.2 on). Each run is judged
again from its raw words, as the audit of the suite does it (tests/test_evidence_audit.py), and

  check 1: whether bit 5 showed after a record, and the hashes of the frames a record read, are taken from that
           new judgment and held against the stored verdict, record by record;
  check 2: the words of a frame are looked up in the run's raw words by the hash the judge gave the frame — every
           hash has to be found — and are used only to count bits.

A frame of a read is named by the census: the read's address, then the addresses the census has after it, in its
order. Nothing here does arithmetic on an address.

What it tabulates is what section 41 said beforehand, and nothing was added after a table had been seen:
  1. every read: run, design, record, address, the frames taken in and each one's content, the state, bit 5 after;
  2. is the flag a function of what was read — the same frames with the same contents, the same answer;
  3. which frame of a read — a content is quiet if some read that took it in did not raise the bit;
  4. each content that raises it against the nearest quiet content of the same frame;
  5. the three candidates: (a) by who wrote, (b) by content alone, (c) by the count;
  6. the earlier reads of block type 1, apart, from the status words of their transfers.

It reads no bitstream, no database and no report of the vendor's tools. The maps that name places are this
project's own.
"""
from __future__ import annotations

import collections
import hashlib
import json
import struct
import sys
from array import array
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import status_seen  # noqa: E402

EVIDENCE = ROOT / "evidence"
FRAME = 101
BIT = 5
MAPS = {"s2_3 ram_map": "s2_3_17A6_2026-11-23/ram_map.json", "s2_4b srl_map": "s2_4b_17A6_2026-11-23/srl_map.json",
        "s2_5b ram_map": "s2_5b_17A6/ram_map.json", "s3_3 ff_map": "s3_3_17A6_2026-12-01/ff_map.json",
        "s3_4 ff_map": "s3_4_part2_17A6/ff_map.json"}
BLOCK_TYPE_1 = ("s1b4_17A6_2026-11-18", "s1b4a_17A6_2026-11-18", "sbit_17A6_2026-11-19")


def name(d: Path) -> str:
    return str(d.relative_to(EVIDENCE))


def judged_again(d: Path, rec: dict) -> dict:
    """The run in `d` judged from its raw words with what it was given — the steps of the suite's audit."""
    stage = rec.get("stage", "s1a")
    raw = (d / "result.bin").read_bytes()
    kept = [p for p in (d.parent / f"expected_{stage}.json", d.parent / "expected.json") if p.is_file()]
    exp = json.loads((kept[0] if kept else s1a_run.STAGES[stage]["expected"]).read_text())
    if rec.get("share"):
        exp = s1a_run.with_share(stage, exp, rec["share"]["index"])
    if stage in s1a_run.PLANS_AT_RUN_TIME:
        exp = s1a_run.with_plan(stage, exp, (rec.get("plan") or {}).get("share"))
    params = list(exp["params"])
    if rec.get("chain"):
        params[s1a_run.P_START] = f"{int(rec['chain']['start'], 16):08x}"
    if rec.get("cor1"):
        params[s1a_run.P_COR1] = f"{int(rec['cor1']['word'], 16):08x}"
    words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
    now = s1a_run.STAGES[stage]["judge"].judge(words, s1a_run.known_for(stage), s1a_run.planned_words(dict(exp, params=params)))
    return json.loads(json.dumps(now))


def shows(word: str | None) -> bool | None:
    return None if not isinstance(word, str) else bool(int(word, 16) >> BIT & 1)


def frames_by_hash(raw: bytes, wanted: set[str], have: dict[str, bytes]) -> None:
    """The words of the frames whose hash is wanted, looked up in the raw words: every window of 101 words."""
    a = array("I"); a.frombytes(raw[:len(raw) // 4 * 4])
    if sys.byteorder == "little":
        a.byteswap()                                     # the judges hash a frame's words most significant byte first
    be = a.tobytes()
    todo = wanted - set(have)
    for k in range(0, len(be) - 4 * FRAME + 1, 4):
        if not todo:
            return
        piece = be[k:k + 4 * FRAME]
        h = hashlib.sha256(piece).hexdigest()
        if h in todo:
            have[h] = piece
            todo.discard(h)


def ones(b: bytes) -> int:
    return int.from_bytes(b, "big").bit_count()


def n_other(a: bytes, b: bytes) -> int:
    return (int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).bit_count()


def other_bits(a: bytes, b: bytes) -> list[tuple[int, int]]:
    """(word, bit) of every bit in which two frames differ; bit 31 is a word's most significant."""
    out = []
    for w in range(FRAME):
        x = int.from_bytes(a[4 * w:4 * w + 4], "big") ^ int.from_bytes(b[4 * w:4 * w + 4], "big")
        out += [(w, k) for k in range(32) if x >> k & 1]
    return out


def places() -> dict[tuple[int, int, int], list[str]]:
    """(address, word, bit) -> the maps of this project that name it."""
    out: dict[tuple[int, int, int], list[str]] = collections.defaultdict(list)
    for label, rel in MAPS.items():
        for e in json.loads((EVIDENCE / rel).read_text())["entries"]:
            if "address" in e:
                far, word, bit = e["address"].split("/")
                key = (int(far, 16), int(word), int(bit))
            else:
                key = (int(e["far"], 16), e["word"], e["bit"])
            if label not in out[key]:
                out[key].append(label)
    return out


def main() -> int:
    census = json.loads((ROOT / "census" / "frame_census_17A6.json").read_text())
    order = s2_2_shares.layout(census)["block0"]
    place_of = {far: k for k, far in enumerate(order)}

    runs, rows, contents, content_no = [], [], [], {}
    words_of: dict[str, bytes] = {}
    checks = collections.Counter()
    no_frame_raised = []
    by_census = collections.Counter()

    def content(h: str) -> int:
        if h not in content_no:
            content_no[h] = len(contents); contents.append(h)
        return content_no[h]

    for rj in sorted(EVIDENCE.rglob("run.json")):
        d = rj.parent
        if not (d / "result.bin").is_file() or not (d / "verdict.json").is_file():
            continue
        stored = json.loads((d / "verdict.json").read_text())
        if not any(isinstance(r, dict) and "int_sts_after" in r for r in stored.get("records") or []):
            continue
        rec = json.loads(rj.read_text())
        now = judged_again(d, rec)
        run_no = len(runs)
        # ---- check 1: the new judgment against the stored verdict, record by record
        checks["runs"] += 1
        if len(now["records"]) != len(stored["records"]):
            checks["runs whose number of records is not the stored verdict's"] += 1
        for x, y in zip(now["records"], stored["records"]):
            checks["records"] += 1
            if shows(x.get("int_sts_after")) != shows(y.get("int_sts_after")):
                checks["records where bit 5 after is not the stored verdict's"] += 1
            if x.get("frame_sha256") != y.get("frame_sha256"):
                checks["records whose frames are not the stored verdict's"] += 1
            if shows(x.get("int_sts_after_clearing_bit_5")):
                checks["records with bit 5 still there after it was cleared"] += 1
        # ---- the PCAP writes of the run, for candidate (a): what stands changed by a write, record by record
        toggles = sorted((w["records"][2], int(w["address"], 16), w["flip"]["word"], w["flip"]["bit"])
                         for w in now.get("writes") or [] if w.get("sent") and w.get("flip"))
        wanted = set()
        n_rows = raised = 0
        for i, r in enumerate(now["records"]):
            up = shows(r.get("int_sts_after"))
            digests = r.get("frame_sha256") or []
            if isinstance(digests, str):
                digests = [digests]
            if not digests:
                if up:
                    no_frame_raised.append([name(d), i, r.get("kind"), r.get("op")])
                continue
            if up is None:
                checks["reads without a status after them (left out)"] += 1
                continue
            far = int(r["far"], 16)
            if far in place_of and place_of[far] + len(digests) <= len(order):
                frames = order[place_of[far]:place_of[far] + len(digests)]
                by_census["reads named by the census"] += 1
                if frames != list(range(far, far + len(digests))):
                    by_census["of them reads whose frames are not one address after another"] += 1
            else:
                frames = list(range(far, far + len(digests)))
                by_census["reads the census does not name (address + k used, and said)"] += 1
            standing = collections.Counter()
            for at, addr, word, bit in toggles:
                if at < i:
                    standing[(addr, word, bit)] ^= 1
            changed = sorted({a for (a, _, _), v in standing.items() if v})
            wanted.update(digests)
            rows.append({"run": run_no, "record": i, "kind": r.get("kind"), "op": r.get("op"), "state": r.get("state"), "far": far,
                         "frames": frames, "contents": [content(h) for h in digests], "raised": up,
                         "changed_by_pcap_here": [a for a in changed if a in frames]})
            n_rows += 1; raised += up
        frames_by_hash((d / "result.bin").read_bytes(), wanted, words_of)
        checks["frame contents not found in the raw words by their hash"] += len(wanted - set(words_of))
        runs.append({"run": name(d), "stage": rec.get("stage"), "design_id": (now.get("pl") or {}).get("id"),
                     "known": str(s1a_run.STAGES[rec.get("stage", "s1a")].get("known", "")).replace(str(ROOT) + "/", ""),
                     "records": len(now["records"]), "reads": n_rows, "reads_with_bit_5_after": raised,
                     "writes_through_pcap_that_change_a_bit": len(toggles), "verdict": now.get("verdict")})

    # ---- 2. a function of what was read?
    answers: dict[tuple, set] = collections.defaultdict(set)
    seen_in: dict[tuple, set] = collections.defaultdict(set)
    count: dict[tuple, int] = collections.Counter()
    for k, row in enumerate(rows):
        key = tuple(zip(row["frames"], row["contents"]))
        answers[key].add(row["raised"]); seen_in[key].add(runs[row["run"]]["design_id"]); count[key] += 1
    mixed = [key for key, a in answers.items() if len(a) > 1]
    function = {"distinct_reads_by_frames_and_contents": len(answers), "of_them_read_more_than_once": sum(1 for key in answers if count[key] > 1),
                "of_them_under_more_than_one_design": sum(1 for key in answers if len(seen_in[key]) > 1),
                "with_both_answers": len(mixed),
                "reads_with_both_answers": [k for k, row in enumerate(rows) if tuple(zip(row["frames"], row["contents"])) in set(mixed)]}

    # ---- 3. which frame of a read
    quiet = {(f, c) for row in rows if not row["raised"] for f, c in zip(row["frames"], row["contents"])}
    left = collections.Counter()
    raising: set[tuple[int, int]] = set()
    open_reads = []
    for k, row in enumerate(rows):
        if not row["raised"]:
            continue
        cands = [(f, c) for f, c in zip(row["frames"], row["contents"]) if (f, c) not in quiet]
        left[len(cands)] += 1
        if len(cands) == 1:
            raising.add(cands[0])
    for k, row in enumerate(rows):
        if row["raised"]:
            cands = [(f, c) for f, c in zip(row["frames"], row["contents"]) if (f, c) not in quiet]
            if len(cands) != 1 and not set(cands) & raising:
                open_reads.append(k)
    which = {"quiet_contents": len(quiet), "raising_contents": len(raising),
             "reads_that_raised_by_frames_not_known_quiet": {str(n): c for n, c in sorted(left.items())},
             "reads_that_raised_with_no_frame_shown_to_raise": open_reads}

    # ---- 4. each raising content against the nearest quiet content of the same frame
    named = places()
    quiet_at: dict[int, list[int]] = collections.defaultdict(list)
    for f, c in sorted(quiet):
        quiet_at[f].append(c)
    per_frame = []
    by_count = collections.Counter()
    for f in sorted({f for f, _ in quiet | raising}):
        q = quiet_at.get(f, [])
        r = sorted(c for ff, c in raising if ff == f)
        entry = {"frame": f"{f:#010x}", "quiet_contents": len(q), "raising_contents": len(r),
                 "ones_in_quiet_contents_odd": sorted({ones(words_of[contents[c]]) & 1 for c in q}),
                 "ones_in_raising_contents_odd": sorted({ones(words_of[contents[c]]) & 1 for c in r}), "raising": []}
        for c in r:
            mine = words_of[contents[c]]
            best = None
            if q:
                qc = min(q, key=lambda x: (n_other(mine, words_of[contents[x]]), x))
                best = (qc, other_bits(mine, words_of[contents[qc]]))
            one = {"content": c, "ones": ones(mine)}
            if best is not None:
                labels = collections.Counter(lab for w, b in best[1] for lab in named.get((f, w, b), ["no map of this project"]))
                one.update(nearest_quiet_content=best[0], bits_other=len(best[1]), words=sorted({w for w, _ in best[1]}),
                           places=[[w, b] for w, b in best[1][:16]], named_by=dict(labels))
                by_count[len(best[1])] += 1
            entry["raising"].append(one)
        if r or len(q) > 1:
            per_frame.append(entry)
    quiet_pairs = collections.Counter()                 # two quiet contents of one frame: in how many bits they differ
    for f, q in quiet_at.items():
        for i in range(len(q)):
            for j in range(i + 1, min(len(q), i + 40)):
                quiet_pairs[n_other(words_of[contents[q[i]]], words_of[contents[q[j]]])] += 1

    # ---- 5. the candidates
    def tally(pred) -> dict:
        right = wrong = unasked = 0
        wrong_rows = []
        for k, row in enumerate(rows):
            p = pred(row)
            if p is None:
                unasked += 1
            elif p == row["raised"]:
                right += 1
            else:
                wrong += 1; wrong_rows.append(k)
        return {"right": right, "wrong": wrong, "not_asked": unasked, "wrong_reads": wrong_rows}

    parity_quiet = {f: {ones(words_of[contents[c]]) & 1 for c in q} for f, q in quiet_at.items()}

    def by_the_count(row) -> bool | None:
        out = False
        for f, c in zip(row["frames"], row["contents"]):
            p = parity_quiet.get(f)
            if not p or len(p) != 1:
                return None                              # no quiet content of this frame, or quiet contents of both kinds
            out |= (ones(words_of[contents[c]]) & 1) not in p
        return out

    mixed_set = set(mixed)
    candidates = {
        "a_by_who_wrote": tally(lambda row: bool(row["changed_by_pcap_here"])),
        "b_by_content_alone": tally(lambda row: None if count[tuple(zip(row["frames"], row["contents"]))] < 2 else
                                    (row["raised"] if tuple(zip(row["frames"], row["contents"])) not in mixed_set else not row["raised"])),
        "c_by_the_count": tally(by_the_count),
        "c_frames_whose_quiet_contents_are_of_both_kinds": sorted(f"{f:#010x}" for f, p in parity_quiet.items() if len(p) > 1),
    }
    ones_odd = collections.Counter()
    for f, c in quiet:
        ones_odd[("quiet", ones(words_of[contents[c]]) & 1)] += 1
    for f, c in raising:
        ones_odd[("raising", ones(words_of[contents[c]]) & 1)] += 1

    # ---- 6. the earlier reads of block type 1, apart
    earlier = []
    for top in BLOCK_TYPE_1:
        for vj in sorted((EVIDENCE / top).rglob("verdict.json")):
            v = json.loads(vj.read_text())
            with_it = [[i, r.get("far"), r.get("frames")] for i, r in enumerate(v.get("records") or [])
                       if any(int(x, 16) >> BIT & 1 for x in ([r["int_sts"]] if isinstance(r.get("int_sts"), str) else r.get("int_sts") or []))]
            earlier.append({"run": name(vj.parent), "records": len(v.get("records") or []), "records_with_bit_5_in_a_status_word_of_theirs": len(with_it),
                            "first": with_it[:1], "last": with_it[-1:], "in_the_header_s_last_reading": bool(int((v.get("header") or {}).get("int_sts_final", "0"), 16) >> BIT & 1)})

    table = {"what": "bit 5 of devcfg.INT_STS after the reads of the stored runs (docs/s4_plan.md, sections 41 and 42)",
             "checks": dict(checks), "naming": dict(by_census), "records_that_read_no_frame_and_had_bit_5_after": no_frame_raised,
             "runs": runs, "contents": contents, "reads": rows, "a_function_of_what_was_read": function, "which_frame_of_a_read": which,
             "frames": per_frame, "raising_contents_by_bits_other_than_the_nearest_quiet": {str(n): c for n, c in sorted(by_count.items())},
             "two_quiet_contents_of_one_frame_by_bits_other": {str(n): c for n, c in sorted(quiet_pairs.items())},
             "contents_by_kind_and_whether_their_ones_are_odd": {f"{kind}, {'odd' if odd else 'even'}": c for (kind, odd), c in sorted(ones_odd.items())},
             "candidates": candidates, "block_type_1_earlier": earlier}
    (HERE / "table.json").write_text("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v)}" for k, v in table.items()) + "\n}\n")

    s = []
    s.append(f"runs {len(runs)}, reads {len(rows)}, with bit 5 after {sum(r['raised'] for r in rows)}, distinct frame contents {len(contents)}")
    s.append(f"naming: {dict(by_census)}")
    s.append(f"records that read no frame and had bit 5 after: {len(no_frame_raised)}")
    s.append(f"2. a function of what was read: { {k: v for k, v in function.items() if k != 'reads_with_both_answers'} }")
    s.append(f"3. which frame: quiet contents {len(quiet)}, raising contents {len(raising)}, reads that raised by frames not known quiet {dict(sorted(left.items()))}, "
             f"reads that raised with no frame shown to raise {len(open_reads)}")
    s.append(f"4. raising contents by bits other than the nearest quiet content of the frame: {dict(sorted(by_count.items()))}")
    s.append(f"   two quiet contents of one frame, by bits other: {dict(sorted(quiet_pairs.items()))}")
    s.append(f"   contents by kind and whether their ones are odd: {table['contents_by_kind_and_whether_their_ones_are_odd']}")
    for label in ("a_by_who_wrote", "b_by_content_alone", "c_by_the_count"):
        c = candidates[label]
        s.append(f"5. {label}: right {c['right']}, wrong {c['wrong']}, not asked {c['not_asked']}")
    s.append(f"   (c) frames whose quiet contents are of both kinds: {len(candidates['c_frames_whose_quiet_contents_are_of_both_kinds'])}")
    s.append(f"6. block type 1, earlier: {sum(1 for e in earlier if e['records_with_bit_5_in_a_status_word_of_theirs'])} of {len(earlier)} runs with bit 5 in a status word of a record")
    (HERE / "summary.txt").write_text("\n".join(s) + "\n")

    print("checks:", json.dumps(dict(checks), indent=1))
    bad = [k for k in checks if k not in ("runs", "records") and not k.startswith("reads without") and checks[k]]
    print("the built-in checks:", "nothing amiss" if not bad else f"AMISS — {bad}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
