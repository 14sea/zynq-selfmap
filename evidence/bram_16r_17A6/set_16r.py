#!/usr/bin/env python3
"""The sets of the two runs of the search made again — README.md here.

    set_16r.py            holds everything below for both sides and prints each set's facts; writes nothing
    set_16r.py --write    and writes expected_bram_16r_low.json and expected_bram_16r_high.json beside this file

A set has the envelope of the search's kept set for its side (evidence/bram_16_17A6/expected_bram_16_0.json, _1) — the
image, the design, the addresses, the registers' words — and the experiment's lists (x16r.py): another list of
accesses, another block, and the words that count them. The list of reads is the search's own. The image is the
project's as BRAM.15 built it; none is built for the experiment.

Held before anything is written, for each side: the search's own plan made here is the kept set, list for list; the
image built here is the image kept beside the search's run, byte for byte; the experiment's frame, cell and gap are
the search's; the list of accesses the experiment makes, asked for two states, is the search's own, entry for entry;
the gap is of thirty-two bits of which the second alone reads one, in the stored frame and in the frame after, and
the table has a cell at none of them in either frame; the block read again is what the README says — one address, the
cell as the one bit that may be turned over, the bits of the gap of the frame written as the only bits that may be
sent other than they read, the cell and the same places of the frame after named, and sixty-five writes: for each
bit of the gap in its order one that turns the cell over and sends that bit other, and one that turns nothing over
and sends that bit other, both naming the same place of the frame after; and a last one that turns the cell over
and sends the bit that reads one other."""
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
import bramw_states as w  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as s41  # noqa: E402
import s4_block2  # noqa: E402
import s4_block3  # noqa: E402
import x16r  # noqa: E402

KEPT = ROOT / "evidence" / "bram_16_17A6"                 # the search's halted chain: its sets and its image
IMAGE = ROOT / "build" / "prober" / "prober.bin"
FRAME = x16r.FRAME
P_STATES, P_READS, P_ENTRIES, P_MAY_WRITE, P_WRITES = 7, 16, 18, 19, 20   # the words of the block of parameters that count the lists


def set_file(side: int) -> Path:
    return HERE / f"expected_bram_16r_{x16r.SIDES[side]}.json"


def hexes(ws) -> list[str]:
    return [f"{x:08x}" for x in ws]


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


def given() -> tuple[dict, dict, object, dict]:
    design, census = json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    return design, census, st.stored_table(design), bramw_judge.stored_base(st.CONTENT[st.SEARCH])["frames"]


def made(side: int) -> tuple[dict, list[str]]:
    design, census, table, frames = given()
    stage = x16r.stage_of(side)
    kept = json.loads((KEPT / f"expected_{stage}.json").read_text())
    search = st.plan_of_search(side, design, census, table, frames)
    if (kept["list"], kept["acc"], kept["wblk"], kept["records"], kept["result_words"], kept["params"]) != (
            hexes(s2_2_shares.list_words(search["reads"])), hexes(search["acc"]), hexes(search["wblk"]), search["records"], search["result_words"], counted(kept["params"], search)):
        raise ValueError("the plan of the search made here is not the set kept beside the search's run")
    image = IMAGE.read_bytes()
    if image != (KEPT / "prober.bin").read_bytes() or (hashlib.sha256(image).hexdigest(), len(image), f"{zlib.crc32(image) & 0xFFFFFFFF:08x}") != (
            kept["image_sha256"], kept["image_bytes"], kept["image_crc32"]):
        raise ValueError("the image built here is not the image kept beside the search's run")
    plan = x16r.plan(side, design, census, table, frames)
    cell, far, after, gap, one = plan["cells"][0], plan["write"][0]["address"], plan["write"][0]["next"], plan["gap"], plan["the_bit_that_reads_one"]
    if plan["cells"] != search["cells"] or gap != search["gap"] or far != search["cells"][0]["address"] or plan["reads"] != search["reads"]:
        raise ValueError("the experiment's frame, cell, gap or list of reads is not the search's")
    as_the_search, held_as_the_search, _ = x16r.accesses(design, cell, (0, search["writes"]), st.STATES)
    if as_the_search != search["entries"] or held_as_the_search != search["held"]:
        raise ValueError("the list of accesses the experiment makes, asked for the search's two states, is not the search's own")
    if len(gap) != 32 or [b["number"] for b in gap if b["reads"]] != [1] or one["number"] != 1 or plan["order"] != list(range(32)):
        raise ValueError("the gap is not of thirty-two bits of which the second alone reads one, asked in their order")
    if [frames[after][b["word"]] >> b["bit"] & 1 for b in gap] != [b["reads"] for b in gap]:
        raise ValueError("the gap of the frame after does not read as the gap of the frame written does in the stored frames")
    cells = {p >> 1 for p in table}
    if any((f << 12 | b["word"] << 5 | b["bit"]) in cells for f in (far, after) for b in gap):
        raise ValueError("a bit of the gap, or the same place of the frame after, is a cell of the table")
    if (far << 12 | cell["word"] << 5 | cell["bit"]) not in cells or frames[far][cell["word"]] >> cell["bit"] & 1 != cell["bit_before"]:
        raise ValueError("the cell is not a cell of the table, or does not read in the stored frame as the plan has it")
    turned = s4_block2.bit_of(cell["word"], cell["bit"])
    here = lambda b: s4_block2.bit_of(b["word"], b["bit"])               # noqa: E731
    there = lambda b: s4_block2.bit_of(FRAME + b["word"], b["bit"])      # noqa: E731
    words = sorted({b["word"] for b in gap})
    mask = lambda word: sum(1 << b["bit"] for b in gap if b["word"] == word)    # noqa: E731
    got, why = s4_block3.read(plan["wblk"])
    if why or got["form"] != 3 or got["fars"] != [far] or got["places"] != [(far, cell["word"], 1 << cell["bit"])]:
        raise ValueError(f"the block is not one of the third form with the one address and the cell as the one bit that may be turned over: {why}")
    if got["other"] != [(far, word, mask(word)) for word in words] or got["named"] != [(far, cell["word"], 1 << cell["bit"])] + [(far, FRAME + word, mask(word)) for word in words]:
        raise ValueError("the block's places are not: the bits of the gap of the frame written, to be sent other; the cell and the same places of the frame after, to be sent as read")
    want_entries, want_names, want_other = [], [], []
    for b in gap:                                                        # in their order: the set holds above that the order is theirs
        want_entries += [(far, turned), (far, s41.FLIP_NONE)]
        want_names += [(turned, here(b), there(b)), (here(b), there(b))]
        want_other += [(here(b),), (here(b),)]
    want_entries.append((far, turned)); want_names.append((turned, here(one))); want_other.append((here(one),))
    if got["entries"] != want_entries or got["names"] != want_names or got["sent_other"] != want_other or len(want_entries) != 65 == plan["writes"]:
        raise ValueError("the block's writes are not: for each bit of the gap one that turns the cell over and one that turns nothing over, each sending that bit other and naming "
                         "the same place of the frame after; and a last one with the bit that reads one")
    column = next(col for col in w.columns_with_cells(design, census, table) if far in col)
    if sum(m for _, m in plan["reads"]) != len(column) or {f + j for f, m in plan["reads"] for j in range(m)} != set(column):
        raise ValueError("the frames read are not the column written, whole")
    if [s["writes"] for s in plan["states"]] != [0, 4, 61] or plan["result_words"] > s41.RESULT_MAX_WORDS or len(plan["entries"]) > x16r.ACC_MAX:
        raise ValueError("the states are not three with no write, four and sixty-one, or the lists are larger than the image takes")
    side_name = x16r.SIDES[side]
    said = [f"the {side_name} side: the cell word {cell['word']} bit {cell['bit']} of {far:#010x}, of {cell.get('name')} (memory {cell['half']}, word {cell['index']} of it); it reads "
            f"{cell['bit_before']} in the stored frame",
            f"the gap: {len(gap)} bits, word {gap[0]['word']} bit {gap[0]['bit']} the first and word {gap[-1]['word']} bit {gap[-1]['bit']} the last; the one that reads one in the stored frame "
            f"is number {one['number']}, word {one['word']} bit {one['bit']}; word {gap[0]['word']} reads {frames[far][gap[0]['word']]:#010x} in the stored frame and "
            f"{frames[after][gap[0]['word']]:#010x} in the frame after, word {gap[-1]['word']} {frames[far][gap[-1]['word']]:#010x} and {frames[after][gap[-1]['word']]:#010x}",
            f"the writes: {plan['writes']} of the frame {far:#010x} — for each bit of the gap in its order one that turns the cell over and one that turns nothing over, each sending "
            "that bit other than it reads and naming the same place of the frame after; and a last one that turns the cell over and sends the bit that reads one other",
            f"the states: {len(plan['states'])} — " + "; ".join(f"{s['name']} ({s['writes']} writes)" for s in plan["states"])
            + f"; in each, {len(plan['reads'])} reads of {sum(m for _, m in plan['reads'])} frames: the column of {far:#010x} whole",
            f"the lists: {len(plan['entries'])} entries in the list of accesses ({len(plan['log'])} of them logged), a block of {len(plan['wblk'])} words; {plan['records']} records, "
            f"{plan['result_words']} words of result (its area holds {s41.RESULT_MAX_WORDS})"]
    exp = the_set(kept, plan, f"BRAM.16r, the search made again the light way (evidence/bram_16r_17A6/README.md), the {side_name} side: under bram_b, the memories holding "
                              f"{plan['content']} — one cell of {cell.get('name')} and the {len(gap)} bits between the cells of two memories in {far:#010x}: each bit asked with the "
                              f"cell turned over and then sent back, {plan['writes']} writes")
    exp["experiment"] = {"name": "BRAM.16r", "side": side_name, "the_envelope_is_that_of": f"evidence/bram_16_17A6/expected_{stage}.json",
                         "other_than_that_set": ["stage", "params", "acc", "wblk", "records", "result_words", "console", "experiment"],
                         "params_other": {str(k): [kept["params"][k], exp["params"][k]] for k in range(32) if kept["params"][k] != exp["params"][k]},
                         "the_cell": {"address": f"{far:#010x}", "word": cell["word"], "bit": cell["bit"], "of": cell.get("name")}, "the_frame_after": f"{after:#010x}",
                         "the_gap": [[b["word"], b["bit"]] for b in gap], "the_order": plan["order"], "the_bit_that_reads_one": one["number"],
                         "the_writes": [[t["what"], t["number"]] for t in plan["search"]], "the_states": [[s["name"], s["writes"]] for s in plan["states"]],
                         "said_beforehand": x16r.said_beforehand(plan)}
    if exp["list"] != kept["list"]:
        raise ValueError("the set's list of reads is not the kept set's")
    return exp, said


def main(argv: list[str]) -> int:
    write = argv[1:] == ["--write"]
    if argv[1:] and not write:
        print(__doc__); return 2
    code = 0
    for side in (0, 1):
        try:
            exp, said = made(side)
        except (ValueError, OSError, KeyError) as e:
            print(f"REFUSED ({x16r.SIDES[side]} side): {e}"); return 2
        for line in said:
            print(line)
        print(f"the image: {exp['image_sha256']} ({exp['image_bytes']} bytes, crc32 {exp['image_crc32']}), as BRAM.15 built it; the words of the parameters that are other: {exp['experiment']['params_other']}")
        text = json.dumps(exp, indent=1) + "\n"
        path = set_file(side)
        if write:
            path.write_text(text)
            print(f"written: {path.relative_to(ROOT)}")
        elif path.is_file():
            same = path.read_text() == text
            print(f"the set of the {x16r.SIDES[side]} side beside this file is the one made now" if same else f"THE SET OF THE {x16r.SIDES[side].upper()} SIDE BESIDE THIS FILE IS NOT THE ONE MADE NOW")
            code = code or int(not same)
        else:
            print(f"no set of the {x16r.SIDES[side]} side is written beside this file")
            code = code or 1
        print()
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
