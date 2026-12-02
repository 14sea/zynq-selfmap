#!/usr/bin/env python3
"""Judge the result of a run of part 1 of S3.4: s3_4_judge, with the layout that run's result has. See s3_4_judge.

    s3_4f_judge.py <result.bin> <share>       one share of block type 0 in seven states

The header of a stage-9 result is as long as the run's list of accesses makes it, so each part of S3.4 has a layout
of its own; the run script knows a result by its layout, and this module says the one of part 1 —
the same for all nineteen shares, whose lists of accesses are one list."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s3_4_judge  # noqa: E402
from s3_4_judge import ERR_MASK, PCFG_DONE, REC, RESULT_MAX_WORDS, STAGE  # noqa: E402,F401

KIND = "find"
SET = s3_4_judge.SETS[KIND]
HDR = s3_4_judge.layout_hdr(KIND)
MAX_RECORDS = (RESULT_MAX_WORDS - HDR) // REC
judge = s3_4_judge.JUDGES[KIND]

if __name__ == "__main__":
    sys.exit(s3_4_judge.main([sys.argv[0], sys.argv[1], KIND, sys.argv[2]] if len(sys.argv) == 3 else ["", "", ""]))
