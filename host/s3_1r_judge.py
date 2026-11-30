#!/usr/bin/env python3
"""Judge the result of the first run of S3.1: the configuration registers read through PCAP with the design s3a loaded
— docs/s3_plan.md, section 17. It is s2_judge in its stage-6 form, as S2.0 and S3.0 under the carrier, with one thing
different: under a design of ours no frame has a known content, and every frame delivered is held to the first
reading of its address in the run (s2_judge, `own_design`). See s2_judge.

What `known` must be is the design's record (pl/s3a/design.json). The carrier's known frames are refused here, as a
run under the carrier is refused nothing by this: its sets name another judge."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_judge  # noqa: E402
from s2_judge import ERR_MASK, MAX_RECORDS, PCFG_DONE, REC  # noqa: E402,F401

STAGE = 6
HDR = s2_judge.header_words(STAGE)
KNOWN = ROOT / "pl" / "s3a" / "design.json"


def judge(words: list[int], known: dict, planned: list[int]) -> dict:
    return s2_judge.judge(words, known, planned, stage=STAGE, own_design=True)


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__ + "\nusage: s3_1r_judge.py <result.bin> [expected_s3_1r.json]")
        return 2
    try:
        words = s2_judge.load(Path(argv[1]))
    except OSError as e:
        print(f"the result cannot be read: {e}"); return 2
    if words is None:
        print(json.dumps({"verdict": "INVALID", "problems": ["the file is not a whole number of 32-bit words"]}, indent=1))
        return 1
    expected = json.loads(Path(argv[2] if len(argv) > 2 else ROOT / "build" / "prober" / "expected_s3_1r.json").read_text())
    result = judge(words, json.loads(KNOWN.read_text()), [int(w, 16) for w in expected["params"]])
    print(json.dumps(result, indent=1))
    return 0 if result["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
