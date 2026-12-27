#!/usr/bin/env python3
"""The set of the second experiment's one run — README.md here.

    set_16s.py            holds everything below and prints the set's facts; writes nothing
    set_16s.py --write    and writes expected_bram_16s.json beside this file

The set has the envelope of the search's kept set for the low side (evidence/bram_16_17A6/expected_bram_16_0.json) —
the image, the design, the addresses, the registers' words — and the experiment's lists (x16s.py): another list of
reads, another list of accesses, another block, and the words that count them. The image is the project's as BRAM.15
built it; none is built for the experiment.

Held before anything is written: the search's own plan made here is the kept set, list for list; the image built
here is the image kept beside the search's run, byte for byte; the block read again has one address — the search's
frame — no cell, one bit that may be sent other than it reads, which is the bit the search's first write sent other,
which the table has no cell at and which reads zero in the stored frame and in the frame after; the same place of the
frame after named and sent as read; and two writes, each naming both."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ.setdefault("SELFMAP_NO_BOARD", "1")
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(HERE))
import bramp_states as st  # noqa: E402
import bramw_judge  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as s41  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
import x16s  # noqa: E402

KEPT = ROOT / "evidence" / "bram_16_17A6"                 # the search's halted chain: its sets and its image
IMAGE = ROOT / "build" / "prober" / "prober.bin"
SET = HERE / "expected_bram_16s.json"
FRAME = x16s.FRAME
P_STATES, P_READS, P_ENTRIES, P_MAY_WRITE, P_WRITES = 7, 16, 18, 19, 20   # the words of the block of parameters that count the lists


def hexes(ws) -> list[str]:
    return [f"{w:08x}" for w in ws]


def counted(par: list[str], plan: dict) -> list[str]:
    out = list(par)
    for k, v in ((P_STATES, len(plan["states"])), (P_READS, len(plan["reads"])), (P_ENTRIES, len(plan["entries"])), (P_MAY_WRITE, plan["may_write"]), (P_WRITES, plan["writes"])):
        out[k] = f"{v:08x}"
    return out


def the_set(kept: dict, plan: dict, stage: str) -> dict:
    """A set of the experiment: the envelope of the search's kept set, the lists of a plan of the experiment."""
    return dict(kept, stage=stage, params=counted(kept["params"], plan), list=hexes(s2_2_shares.list_words(plan["reads"])), acc=hexes(plan["acc"]),
                wblk=hexes(plan["wblk"]), records=plan["records"], result_words=plan["result_words"],
                console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (plan["records"], plan["result_words"])])


def made() -> tuple[dict, list[str]]:
    design, census = json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    table = st.stored_table(design)
    frames = bramw_judge.stored_base(st.CONTENT[st.SEARCH])["frames"]
    kept = json.loads((KEPT / f"expected_{x16s.STAGE}.json").read_text())
    search = st.plan_of_search(0, design, census, table, frames)
    if (kept["list"], kept["acc"], kept["wblk"], kept["records"], kept["result_words"], kept["params"]) != (
            hexes(s2_2_shares.list_words(search["reads"])), hexes(search["acc"]), hexes(search["wblk"]), search["records"], search["result_words"], counted(kept["params"], search)):
        raise ValueError("the plan of the search made here is not the set kept beside the search's run")
    image = IMAGE.read_bytes()
    if image != (KEPT / "prober.bin").read_bytes() or (hashlib.sha256(image).hexdigest(), len(image), f"{zlib.crc32(image) & 0xFFFFFFFF:08x}") != (
            kept["image_sha256"], kept["image_bytes"], kept["image_crc32"]):
        raise ValueError("the image built here is not the image kept beside the search's run")
    plan = x16s.plan(design, census, table, frames)
    bit, far, after = plan["the_bit"], plan["write"][0]["address"], plan["write"][0]["next"]
    here, there = s4_block2.bit_of(bit["word"], bit["bit"]), s4_block2.bit_of(FRAME + bit["word"], bit["bit"])
    if far != search["cells"][0]["address"] or plan["gap"] != search["gap"]:
        raise ValueError("the experiment's frame or gap is not the search's")
    first, why_s = s4_block3.read(search["wblk"])                      # the search's block: its first write sent this bit other, and that write is the one that halted it
    if why_s or first["entries"][0][0] != far or first["sent_other"][0] != (here,):
        raise ValueError("the bit of the experiment is not the one the search's first write sent other than it read")
    got, why = s4_block3.read(plan["wblk"])
    if why or got["form"] != 3 or got["fars"] != [far] or got["places"] != []:
        raise ValueError(f"the block is not one of the third form with the one address and no cell: {why}")
    if got["other"] != [(far, bit["word"], 1 << bit["bit"])] or got["named"] != [(far, FRAME + bit["word"], 1 << bit["bit"])]:
        raise ValueError("the block's places are not: the bit, to be sent other; the same place of the frame after, to be sent as read")
    if got["entries"] != [(far, s41.FLIP_NONE)] * x16s.N_WRITES or got["names"] != [(here, there)] * x16s.N_WRITES or got["sent_other"] != [(here,)] * x16s.N_WRITES:
        raise ValueError("the block's writes are not: two, no cell turned over, each naming the bit and the same place of the frame after, the bit alone sent other")
    cells = {p >> 1 for p in table}
    if any((f << 12 | bit["word"] << 5 | bit["bit"]) in cells or frames[f][bit["word"]] >> bit["bit"] & 1 for f in (far, after)):
        raise ValueError("the bit, or the same place of the frame after, is a cell of the table or does not read zero in the stored frames")
    if len(plan["gap"]) != 32 or [b["number"] for b in plan["gap"] if b["reads"]] != [1] or bit["number"] != 0:
        raise ValueError("the gap is not of thirty-two bits of which the second alone reads one, or the bit is not its first")
    if plan["columns"][0] != far & ~0x7F or len(plan["columns"]) != 4 or sum(m for _, m in plan["reads"]) != 4 * plan["frames_of_the_column_written"]:
        raise ValueError("the frames read are not four columns whole, the column written among them")
    said = [f"the bit: word {bit['word']} bit {bit['bit']} of {far:#010x}, the first of the {len(plan['gap'])} bits of the gap of the search's frame; it reads zero in the stored frame "
            f"(word {bit['word']} reads {frames[far][bit['word']]:#010x}) and in the frame after (word {bit['word']} of {after:#010x} reads {frames[after][bit['word']]:#010x}); the table has no cell there",
            f"the writes: {x16s.N_WRITES}, each of the frame {far:#010x} and the frame after it as reading B has them, with word {bit['word']} bit {bit['bit']} of the frame written sent other "
            "than it reads; no cell is turned over; nothing else can be other than reading B",
            f"the states: {len(plan['states'])} — {', '.join(s['name'] for s in plan['states'])}; in each, {len(plan['reads'])} reads of {sum(m for _, m in plan['reads'])} frames: the columns "
            + ", ".join(f"{c:#010x}" for c in plan["columns"]) + f" whole ({plan['frames_of_the_column_written']} frames each)",
            f"the lists: {len(plan['entries'])} entries in the list of accesses, a block of {len(plan['wblk'])} words; {plan['records']} records, {plan['result_words']} words of result "
            f"(its area holds {s41.RESULT_MAX_WORDS})"]
    exp = the_set(kept, plan, f"BRAM.16s, the second experiment of 2026-12-27 (evidence/bram_16s_17A6/README.md): under bram_b, the memories holding {plan['content']} — word {bit['word']} bit "
                              f"{bit['bit']} of {far:#010x}, the first bit of the gap of the search's frame, sent other than it reads by a write and again by a second; no cell turned over")
    exp["experiment"] = {"name": "BRAM.16s", "the_envelope_is_that_of": f"evidence/bram_16_17A6/expected_{x16s.STAGE}.json",
                         "other_than_that_set": ["stage", "params", "list", "acc", "wblk", "records", "result_words", "console", "experiment"],
                         "params_other": {str(k): [kept["params"][k], exp["params"][k]] for k in range(32) if kept["params"][k] != exp["params"][k]},
                         "the_bit": {"address": f"{far:#010x}", "word": bit["word"], "bit": bit["bit"]}, "the_frame_after": f"{after:#010x}",
                         "the_gap": [[b["word"], b["bit"]] for b in plan["gap"]], "columns_read": [f"{c:#010x}" for c in plan["columns"]],
                         "frames_of_the_column_written": plan["frames_of_the_column_written"],
                         "said_beforehand": x16s.said_beforehand(plan["frames_of_the_column_written"])}
    return exp, said


def main(argv: list[str]) -> int:
    try:
        exp, said = made()
    except (ValueError, OSError, KeyError) as e:
        print(f"REFUSED: {e}"); return 2
    for line in said:
        print(line)
    print(f"the image: {exp['image_sha256']} ({exp['image_bytes']} bytes, crc32 {exp['image_crc32']}), as BRAM.15 built it; the words of the parameters that are other: {exp['experiment']['params_other']}")
    text = json.dumps(exp, indent=1) + "\n"
    if argv[1:] == ["--write"]:
        SET.write_text(text)
        print(f"written: {SET.relative_to(ROOT)}")
    elif SET.is_file():
        print("the set beside this file is the one made now" if SET.read_text() == text else "THE SET BESIDE THIS FILE IS NOT THE ONE MADE NOW")
        return 0 if SET.read_text() == text else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
