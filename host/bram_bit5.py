#!/usr/bin/env python3
"""Bit 5 of the status and the frames of block type 1 — docs/bram_plan.md, sections 3 and 11.

    bram_bit5.py s1b4                hold the map of the check bits to the stored runs of S1b.4 and print what it gives
    bram_bit5.py runs DIR            hold it to the reads of block type 1 in the stored runs under DIR (stage 9)

The map (host/check_word.py; docs/s5_plan.md, section 18) was solved from frames of block type 0 alone. Whether it
says anything of a frame of block type 1 was not known when this was written: this program asks, of what is stored,
and "it says nothing" is an answer.

**S1b.4** walked block type 1 under the carrier, before any stage read the status after each read and cleared the
bit: a record of it keeps the status as its transfer of frames ended, and the bit, once set, stays to the end of the
run. So what the map says of a run is the first record that delivers a frame whose check is not what its content
gives; from that record on the bit must show, and before it it must not.

**A run of this stage** reads the status after every read of its list and clears the bit where it shows (stage 9), so
there every read is a question of its own, as host/check_word.py asks it of block type 0.

Nothing here judges a run, reads a database, or is read by a program that does."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import check_word  # noqa: E402
from s1b0_judge import DATA, FARBLK, FRAME, REC  # noqa: E402

S1B4 = ROOT / "evidence" / "s1b4_17A6_2026-11-18"
SEU_ERR = 1 << 5
WALK_STAGE = 4                                                        # the stage of the walk, whose records S1b.4 stored
NAMES = {(True, True): "said_and_shown", (False, False): "said_not_and_not_shown", (True, False): "said_and_not_shown", (False, True): "said_not_and_shown",
         (None, True): "nothing_said_and_shown", (None, False): "nothing_said_and_not_shown"}


def records(words: list[int]):
    if len(words) < 64 or words[6] != REC or words[7] + REC * words[3] != len(words):
        raise ValueError("the result is not whole")
    for i in range(words[3]):
        yield words[words[7] + REC * i: words[7] + REC * (i + 1)]


def walk_reads(words: list[int]):
    """The reads of a stored run of the walk, in order: (the address, the frames delivered, the status as the transfer
    of frames ended). A record that delivered none — the reference frame's is not one of the walk; the pad alone; a
    read that failed — has no frames and is given all the same: its status is one the bit can be seen in."""
    if len(words) < 64:
        raise ValueError("the result is not whole")
    if words[34] != WALK_STAGE:
        raise ValueError(f"the result is of stage {words[34]}, not of the walk")
    for r in records(words):
        if r[1] or r[2]:
            continue                                                  # the reference frame, or a read that failed
        n = r[14] if 0 <= r[14] <= 3 else 0
        yield r[0], [tuple(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)]) for j in range(n)], r[FARBLK]


def hold_walk(check: check_word.Check, root: Path = S1B4) -> dict:
    """Every stored run of S1b.4 against the map: from which read on the map says the bit shows, and from which it
    showed."""
    runs = []
    for d in sorted(p for p in root.glob("run??") if p.is_dir()):
        if json.loads((d / "run.json").read_text()).get("verdict") != "PASS":
            raise ValueError(f"{d} is no passing run")
        said_at = shown_at = None
        frames = 0
        kinds: Counter = Counter()
        lost = []
        every = list(walk_reads(check_word.words_of(d / "result.bin")))
        for k, (far, delivered, status) in enumerate(every):
            frames += len(delivered)
            for f in delivered:
                s = check.syndrome(f)
                kinds["nothing said" if s is None else "its check is what its content gives" if s == 0 else "its check is not what its content gives"] += 1
                if s and said_at is None:
                    said_at = k
            if status & SEU_ERR and shown_at is None:
                shown_at = k
            if shown_at is not None and not status & SEU_ERR:
                lost.append(k)
        runs.append({"dir": d.name, "reads": len(every), "frames": frames, "frames_of_which": dict(sorted(kinds.items())),
                     "the_map_says_the_bit_shows_from_read": said_at, "it_showed_from_read": shown_at,
                     "at": None if shown_at is None else f"{every[shown_at][0]:#010x}", "shown_and_then_not": lost,
                     "as_the_map_says": said_at == shown_at and not lost and "nothing said" not in kinds})
    return {"what": "the stored runs of S1b.4 (block type 1 under the carrier) held to the map of the check bits, which was solved from frames of block type 0",
            "from": str(root.relative_to(ROOT)) if root.is_relative_to(ROOT) else root.name, "map": str(check_word.MAP.relative_to(ROOT)),
            "runs": len(runs), "runs_as_the_map_says": sum(r["as_the_map_says"] for r in runs),
            "runs_in_which_the_bit_showed": sum(r["it_showed_from_read"] is not None for r in runs),
            "frames": sum(r["frames"] for r in runs), "frames_of_which": dict(sorted(sum((Counter(r["frames_of_which"]) for r in runs), Counter()).items())),
            "by_run": runs}


def list_reads(words: list[int], block_type: int = 1):
    """The reads of a list in a stored result of stage 9 that deliver frames of the block type: (the frames, whether
    bit 5 showed after the read)."""
    if len(words) < 64:
        raise ValueError("the result is not whole")
    if words[34] < check_word.FIRST_STAGE:
        raise ValueError(f"a result of stage {words[34]} has no status after its reads")
    for r in records(words):
        if r[1] or r[2] or not 1 <= r[14] <= 3 or r[15] >= 0x200 or r[0] >> 23 & 7 != block_type:
            continue
        yield [tuple(r[DATA + FRAME * (j + 1): DATA + FRAME * (j + 2)]) for j in range(r[14])], bool(r[FARBLK + 7] & SEU_ERR)


def hold_runs(check: check_word.Check, root: Path, block_type: int = 1) -> dict:
    """Every read of the block type in the stored runs under `root` against the map: what it says of bit 5, and
    whether the bit showed."""
    by: dict[str, Counter] = {}
    for path in sorted(root.rglob("result.bin")):
        if not (path.parent / "verdict.json").is_file():
            continue
        c = Counter((check.raises(frames), shown) for frames, shown in list_reads(check_word.words_of(path), block_type))
        if c:
            by[str(path.parent.relative_to(root))] = c
    every = sum(by.values(), Counter())
    return {"runs": len(by), "reads": sum(every.values()), **{n: every[k] for k, n in NAMES.items()},
            "by_run": {d: {n: c[k] for k, n in NAMES.items() if c[k]} for d, c in by.items()}}


def main(argv: list[str]) -> int:
    if argv[1:] == ["s1b4"]:
        print(json.dumps(hold_walk(check_word.stored_map()), indent=1))
        return 0
    if argv[1:2] == ["runs"] and len(argv) == 3:
        print(json.dumps(hold_runs(check_word.stored_map(), Path(argv[2])), indent=1))
        return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
