#!/usr/bin/env python3
"""Which bits of the status register showed in a run that are neither an error nor usual (docs/s1b_plan.md, section 54).

    status_seen.py <verdict.json | directory> ...        prints the list as JSON

A directory stands for the verdicts in it: its own `verdict.json`, or those of its `runNN` directories in order.

The judges hold every status word of a run against the error mask and ask that PCFG_DONE is set; a bit that is neither
passes unseen. In S1b.4 one did (bit 5, in 14 of 21 runs) and was found only by looking at the status left after the
runs. This program lists such bits from the verdicts the judges wrote, stored or new: for every run, each bit that
showed in some status word and is in neither the error mask nor USUAL, the first record at which it showed, and
whether it stayed. It judges nothing and changes no verdict: a bit listed here is something seen, not a failure.

From stage 8 on a record has two more status words beside those of its transfers: the status read after the record's
register was read (`int_sts_after`), and — where bit 5 showed there and was cleared — the status read after the
clearing (`int_sts_after_clearing_bit_5`). They are listed apart — `seen_after`, in the listing under
`after_records` — and what is listed of the transfers' words is as it was: the listings stored with earlier runs are
of those words. (Till 2026-12-06 the two
words were not looked at here, and a bit that showed in them alone was not listed: the review of 847d898,
docs/s4_plan.md, section 27.)

It reads no database and knows nothing of any part. The one name it carries is from UG585's register reference.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
from s1a_judge import ERR_MASK  # noqa: E402

USUAL = 0x50033004          # the status after a clean run before S1b.4; every status word of the verdicts stored till then lies in it or in the error mask
NAMES = {5: "PCFG_SEU_ERR (UG585, devcfg.INT_STS: triggers when PL detects POST_CRC or ECC error)"}


def seen(verdict: dict) -> dict:
    """The bits outside ERR_MASK and USUAL in the status words of one run, in the order the run took them."""
    header = verdict.get("header") or {}
    words: list[tuple[int, dict]] = []                   # (status word, where it was read)
    if "int_sts_initial" in header:
        words.append((int(header["int_sts_initial"], 16), {"where": "the header's first reading"}))
    for i, r in enumerate(verdict.get("records") or []):
        sts = r.get("int_sts") or []
        sts = [sts] if isinstance(sts, str) else list(sts)     # the record of a write has the one word of its transfer, written as a word and not as a list (host/s4_judge.py)
        where = {"where": "a record", "record": i, **{k: r[k] for k in ("kind", "far", "frames") if k in r}, "status_words": sts}
        words += [(int(x, 16), where) for x in sts]
    if "int_sts_final" in header:
        words.append((int(header["int_sts_final"], 16), {"where": "the header's last reading"}))
    other = 0xFFFFFFFF & ~(ERR_MASK | USUAL)
    bits = []
    for b in range(32):
        if not other >> b & 1:
            continue
        has = [bool(w >> b & 1) for w, _ in words]
        if not any(has):
            continue
        first = has.index(True)
        bits.append({"bit": b, "name": NAMES.get(b), "first": words[first][1], "words_with_it": sum(has), "words": len(has),
                     "stayed_once_it_showed": all(has[first:]), "in_the_last_word": has[-1]})
    return {"status_words": len(words), "bits": bits}


AFTER = ("int_sts_after", "int_sts_after_clearing_bit_5")


def seen_after(verdict: dict) -> dict:
    """The same of the status read after a record and of the status read once bit 5 was cleared: for each bit outside
    ERR_MASK and USUAL, the records after which it showed, those of them none of whose own status words had it, and
    the records where it was still there after bit 5 was cleared."""
    words: list[tuple[int, int, str]] = []               # (status word, record, which of the two)
    own: dict[int, int] = {}                             # record -> every bit of the status words of its transfers
    for i, r in enumerate(verdict.get("records") or []):
        sts = r.get("int_sts") or []
        sts = [sts] if isinstance(sts, str) else list(sts)
        for x in sts:
            own[i] = own.get(i, 0) | int(x, 16)
        words += [(int(r[key], 16), i, key) for key in AFTER if isinstance(r.get(key), str)]
    other = 0xFFFFFFFF & ~(ERR_MASK | USUAL)
    bits = []
    for b in range(32):
        after = [i for w, i, key in words if key == AFTER[0] and w >> b & 1]
        cleared = [i for w, i, key in words if key == AFTER[1] and w >> b & 1]
        if other >> b & 1 and (after or cleared):
            bits.append({"bit": b, "name": NAMES.get(b), "after_records": after, "of_them_with_it_in_no_status_word_of_the_record": [i for i in after if not own.get(i, 0) >> b & 1],
                         "still_there_after_bit_5_was_cleared": cleared})
    return {"status_words": len(words), "bits": bits}


def verdicts(arg: Path) -> list[Path]:
    if arg.is_file():
        return [arg]
    if (arg / "verdict.json").is_file():
        return [arg / "verdict.json"]
    return sorted(p for p in arg.glob("run[0-9][0-9]/verdict.json"))


def main(argv: list[str]) -> int:
    files = [f for a in argv[1:] for f in verdicts(Path(a))] if len(argv) > 1 and all(Path(a).exists() for a in argv[1:]) else []
    if not files:
        print(__doc__); return 2
    read = [(f, json.loads(f.read_text())) for f in files]
    runs = [{"run": str(f.parent), **seen(v), "after_records": seen_after(v)} for f, v in read]
    print(json.dumps({"error_mask": f"{ERR_MASK:#010x}", "usual": f"{USUAL:#010x}", "runs": len(runs),
                      "runs_with_such_a_bit": [r["run"] for r in runs if r["bits"]],
                      "bits": sorted({b["bit"] for r in runs for b in r["bits"]}),
                      "runs_with_such_a_bit_after_a_record": [r["run"] for r in runs if r["after_records"]["bits"]],
                      "bits_after_records": sorted({b["bit"] for r in runs for b in r["after_records"]["bits"]}), "by_run": runs}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
