#!/usr/bin/env python3
"""The set of the experiment's one run — README.md here.

    make_set.py            holds everything below and prints the set's facts; writes nothing
    make_set.py --write    and writes expected_bram_16h.json beside this file

The set is the set of run 1 of the search as it is kept beside the search's halted chain
(evidence/bram_16_17A6/expected_bram_16_1.json), in which the write list is the experiment's (x16h.py) and nothing
else is other but what follows from that: the write block, the list of accesses — the search's with the accesses of
its writes 4 to 32 taken out — and the words that count them. The image is the project's as BRAM.15 built it; none is
built for the experiment.

Held before anything is written: the search's own plan made here is the kept set, list for list — so the programs
called here are the ones that made it; the image built here is the image kept beside the search's run, byte for byte;
the experiment's plan has the search's cell, frame and list of reads; its list of accesses is the search's with those
of the writes after the fourth taken out; the block read again has one address, one cell, one bit that may be sent
other than it reads — the one bit of the gap that reads one in the stored frame, which the table has no cell at — and
four writes, the last two of which name it."""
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
import x16h  # noqa: E402

KEPT = ROOT / "evidence" / "bram_16_17A6"                 # the search's halted chain: its sets and its image
IMAGE = ROOT / "build" / "prober" / "prober.bin"
SET = HERE / "expected_bram_16h.json"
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
    kept = json.loads((KEPT / f"expected_{x16h.STAGE}.json").read_text())
    search = st.plan_of_search(x16h.SIDE, design, census, table, frames)
    if (kept["list"], kept["acc"], kept["wblk"], kept["records"], kept["result_words"], kept["params"]) != (
            hexes(s2_2_shares.list_words(search["reads"])), hexes(search["acc"]), hexes(search["wblk"]), search["records"], search["result_words"], counted(kept["params"], search)):
        raise ValueError("the plan of the search made here is not the set kept beside the search's run")
    image = IMAGE.read_bytes()
    if image != (KEPT / "prober.bin").read_bytes() or (hashlib.sha256(image).hexdigest(), len(image), f"{zlib.crc32(image) & 0xFFFFFFFF:08x}") != (
            kept["image_sha256"], kept["image_bytes"], kept["image_crc32"]):
        raise ValueError("the image built here is not the image kept beside the search's run")
    plan = x16h.plan(x16h.SIDE, design, census, table, frames)
    cell, one, far = plan["cells"][0], plan["the_bit_that_reads_one"], plan["cells"][0]["address"]
    if (plan["cells"], plan["reads"], plan["stretch"], plan["gap"], plan["write"], plan["may_write"], plan["states"][0]) != (
            search["cells"], search["reads"], search["stretch"], search["gap"], search["write"], search["may_write"], search["states"][0]):
        raise ValueError("the experiment's plan has another cell, frame, gap or list of reads than the search's")
    # the list of accesses: the search's, the accesses of its writes after the fourth taken out
    es, ex, n = search["entries"], plan["entries"], x16h.N_WRITES
    first = es.index(s41.mark_write(0)) - 1                             # each write's accesses begin one entry before its mark
    each, over = divmod(len(es) - len(ex), search["writes"] - n)
    if over or es.index(s41.mark_write(1)) - 1 != first + each or ex != es[:first + n * each] + es[first + search["writes"] * each:]:
        raise ValueError("the experiment's list of accesses is not the search's with the accesses of its writes after the fourth taken out")
    # the block, read again
    got, why = s4_block3.read(plan["wblk"])
    turned, place = s4_block2.bit_of(cell["word"], cell["bit"]), s4_block2.bit_of(one["word"], one["bit"])
    if why or got["form"] != 3 or got["fars"] != [far] or got["places"] != [(far, cell["word"], 1 << cell["bit"])] or got["named"] != got["places"]:
        raise ValueError(f"the block is not one of the third form with the one address and the one cell: {why}")
    if got["other"] != [(far, one["word"], 1 << one["bit"])]:
        raise ValueError("the block lets another bit than the one that reads one be sent other than it reads")
    if got["entries"] != [(far, turned)] * n or got["names"] != [(turned,), (turned,), (turned, place), (turned, place)] or got["sent_other"] != [(), (), (place,), (place,)]:
        raise ValueError("the block's writes are not: the cell turned over four times, the last two with the bit that reads one sent other")
    if (far << 12 | one["word"] << 5 | one["bit"]) in {p >> 1 for p in table} or not frames[far][one["word"]] >> one["bit"] & 1:
        raise ValueError("the bit sent other is a cell of the table, or does not read one in the stored frame")
    if [b["number"] for b in plan["gap"] if b["reads"]] != [one["number"]] or len(plan["gap"]) != 32:
        raise ValueError("the gap is not of thirty-two bits of which one reads one in the stored frame")
    if frames[far][cell["word"]] >> cell["bit"] & 1 != cell["bit_before"]:
        raise ValueError("the cell does not read in the stored frame what the plan has it hold")
    said = [f"the cell: {cell['name']} address {cell['index']} bit {cell['bit_of_word']} (holds {cell['loaded']}) at {far:#010x}/{cell['word']}/{cell['bit']}, the {plan['side']} side of its gap",
            f"the gap: {len(plan['gap'])} bits, word {plan['gap'][0]['word']} bit {plan['gap'][0]['bit']} to word {plan['gap'][-1]['word']} bit {plan['gap'][-1]['bit']}; "
            f"in the stored frame bit {one['number']} of them (word {one['word']} bit {one['bit']}) reads one and the others zero",
            f"the stored frame: word {cell['word']} reads {frames[far][cell['word']]:#010x}, word {one['word']} reads {frames[far][one['word']]:#010x}",
            f"the writes: {n}, each of the frame {far:#010x} and the frame after it as reading B has them, with word {cell['word']} bit {cell['bit']} turned over; "
            f"writes {list(x16h.SENT_OTHER)} with word {one['word']} bit {one['bit']} sent other than it reads as well; nothing else can be other than reading B",
            f"the lists: {len(plan['reads'])} reads a state, {len(plan['states'])} states, {len(plan['entries'])} entries in the list of accesses "
            f"(the search's {len(es)} less {each} for each of {search['writes'] - n} writes), a block of {len(plan['wblk'])} words; {plan['records']} records, {plan['result_words']} words of result"]
    exp = the_set(kept, plan, f"BRAM.16h, the experiment of 2026-12-27 (evidence/bram_16h_17A6/README.md): under bram_b, the memories holding {plan['content']} — one cell of "
                              f"{cell['name']}, on the {plan['side']} side of its gap, turned over by each of {n} writes: two with every bit of the gap as it reads, "
                              "two with the one bit of the gap that reads one sent other than it reads")
    exp["experiment"] = {"name": "BRAM.16h", "the_set_it_is_made_from": f"evidence/bram_16_17A6/expected_{x16h.STAGE}.json",
                         "other_than_that_set": ["stage", "params", "acc", "wblk", "records", "result_words", "console", "experiment"],
                         "params_other": {str(k): [kept["params"][k], exp["params"][k]] for k in range(32) if kept["params"][k] != exp["params"][k]},
                         "the_cell": {"address": f"{far:#010x}", "word": cell["word"], "bit": cell["bit"]},
                         "the_gap": [[b["word"], b["bit"]] for b in plan["gap"]],
                         "sent_other_than_read_in_writes": {str(k): [{"address": f"{far:#010x}", "word": one["word"], "bit": one["bit"]}] for k in x16h.SENT_OTHER},
                         "said_beforehand": x16h.SAID_BEFOREHAND}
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
