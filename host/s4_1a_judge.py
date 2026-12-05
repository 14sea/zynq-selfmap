#!/usr/bin/env python3
"""Judge the result of the run `loaded` of S4 (the set s4_1a): s4_judge, with the layout that run's result has. See s4_judge.

The header of a stage-10 result is as long as the run's list of accesses makes it; the run script knows a result by
its layout, and this module says this run's."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s4_judge  # noqa: E402
from s4_judge import ERR_MASK, PCFG_DONE, REC, STAGE  # noqa: E402,F401

KIND = "loaded"
# Where the records begin: the header, the PL block, and a log with room for the prober's own access and every access
# of the run's list. Written here and not worked out from the plan when this module is loaded: the run script loads
# every judge, and a plan that cannot be made must fail what uses the plan, not everything that names a stage. A test
# holds the number to what the plan gives (tests/test_s4_host.py).
LOG_ACCESSES = 1366
HDR = 64 + 16 + 2 * LOG_ACCESSES
MAX_RECORDS = (s4_judge.RESULT_MAX_WORDS - HDR) // REC


def judge(words: list[int], known: dict | None, planned: list[int]) -> dict:
    return s4_judge.judge_kind(words, known, planned, KIND)


if __name__ == "__main__":
    sys.exit(s4_judge.main([sys.argv[0], sys.argv[1], KIND] if len(sys.argv) == 2 else ["", "", ""]))
