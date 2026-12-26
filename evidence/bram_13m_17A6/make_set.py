#!/usr/bin/env python3
"""The set of the experiment's one run — README.md here.

    make_set.py            holds everything below and prints the set's facts; writes nothing
    make_set.py --write    and writes expected_bram_13m.json beside this file

The set is the set of run 0 of BRAM.13 as it is kept beside that run (evidence/bram_13_17A6/expected_bram_13_0.json),
in which two things are other and nothing else: the write block is the step's in its second form, each write naming
the place that reads one of its cell's ten words (host/x_mask.py); and the image is the experiment's
(build/prober_x/prober.bin, built with -DSM_X_MASK).

Held before anything is written: the step's plan made here is the kept set, list for list; each cell's place is
found from the table of BRAM.7 and the frames BRAM.6 stored (x_mask.place_of) and is the one the arithmetic gives;
the stored frame reads one there and the table has no cell there; the image built without the experiment is the
image kept beside the run of BRAM.13, byte for byte."""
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
import bramw_judge  # noqa: E402
import bramw_states as st  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_block2  # noqa: E402
import x_mask  # noqa: E402

STEP, RUN = 13, 0
KEPT = ROOT / "evidence" / "bram_13_17A6"                 # the halted chain of BRAM.13: its set and its image
IMAGE_X = ROOT / "build" / "prober_x" / "prober.bin"
IMAGE = ROOT / "build" / "prober" / "prober.bin"
SET = HERE / "expected_bram_13m.json"
NAME = "bram_13m"


def made() -> tuple[dict, list[str]]:
    design, census = json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    table = st.stored_table(design)
    plan = st.plan_of(STEP, RUN, design, census, table)
    kept = json.loads((KEPT / f"expected_{st.set_name(STEP, RUN)}.json").read_text())
    said = []
    hexes = lambda ws: [f"{w:08x}" for w in ws]           # noqa: E731
    if (kept["list"], kept["acc"], kept["wblk"]) != (hexes(s2_2_shares.list_words(plan["reads"])), hexes(plan["acc"]), hexes(plan["wblk"])):
        raise ValueError("the plan of the step made here is not the set kept beside the run of BRAM.13")
    if IMAGE.read_bytes() != (KEPT / "prober.bin").read_bytes() or hashlib.sha256(IMAGE.read_bytes()).hexdigest() != kept["image_sha256"]:
        raise ValueError("the image built here without the experiment is not the image kept beside the run of BRAM.13")
    frames = bramw_judge.stored_base(st.CONTENT[STEP])["frames"]
    cells_all = {p >> 1 for p in table}                   # every place of a cell: address << 12 | word << 5 | bit
    for c in plan["cells"]:
        far = c["address"]
        word, bit = x_mask.place_of(c, table, design, list(frames[far]))
        if not x_mask.is_place(far, word, bit) or (far << 12 | word << 5 | bit) in cells_all or not frames[far][word] >> bit & 1:
            raise ValueError(f"the place of the cell in {far:#010x} is not one of the ten, or is a cell, or does not read one in the stored frame")
        if frames[far][c["word"]] >> c["bit"] & 1 != c["bit_before"]:
            raise ValueError(f"the cell in {far:#010x} does not read in the stored frame what the plan has it hold")
        said.append(f"{c['name']} address {c['index']} bit {c['bit_of_word']} (holds {c['loaded']}) at {far:#010x}/{c['word']}/{c['bit']}: "
                    f"the place {far:#010x}/{word}/{bit}, which reads 1 in the stored frame and is no cell; word {word} of that frame reads {frames[far][word]:#010x}")
    block = x_mask.block(plan)
    got, why = s4_block2.read(block)
    if why or got["entries"] != [tuple(e) for e in plan["write_list"]] or got["places"] != [tuple(p) for p in plan["places"]] or got["fars"] != [w["address"] for w in plan["write"]]:
        raise ValueError(f"the block made is not the step's addresses, places and writes in its second form: {why}")
    if any(len(n) != 1 or not x_mask.is_place(far, n[0] >> 8, n[0] & 0xFF) for (far, _), n in zip(got["entries"], got["names"])):
        raise ValueError("a write of the block does not name one of the ten places of its frame, and that alone")
    image = IMAGE_X.read_bytes()
    exp = dict(kept, stage=f"BRAM.13m, the experiment of 2026-12-26 (evidence/bram_13m_17A6/README.md): run 0 of BRAM.13 — under bram_b, the memories holding {plan['content']}, "
                           f"{len(plan['cells'])} cell(s) of " + ", ".join(c["name"] for c in plan["cells"]) + ", each turned over by a write and turned back by another — "
                           "with the place that reads one of the cell's ten words sent as zero in every write, by the experiment's image",
               image_bytes=len(image), image_sha256=hashlib.sha256(image).hexdigest(), image_crc32=f"{zlib.crc32(image) & 0xFFFFFFFF:08x}",
               wblk=hexes(block),
               experiment={"x_mask": True, "the_set_it_is_made_from": f"evidence/bram_13_17A6/expected_{st.set_name(STEP, RUN)}.json",
                           "other_than_that_set": ["wblk", "image_bytes", "image_sha256", "image_crc32", "stage", "experiment"],
                           "image_built_with": "-DSM_X_MASK", "the_image_without_it": kept["image_sha256"],
                           "places_sent_as_zero": [{"address": f"{far:#010x}", "word": n[0] >> 8, "bit": n[0] & 0xFF} for (far, _), n in zip(got["entries"], got["names"])]})
    return exp, said


def main(argv: list[str]) -> int:
    try:
        exp, said = made()
    except (ValueError, OSError, KeyError) as e:
        print(f"REFUSED: {e}"); return 2
    for line in said:
        print(line)
    print(f"the block: {len(exp['wblk'])} words, second form; {int(exp['wblk'][31], 16)} writes; image {exp['image_sha256']} ({exp['image_bytes']} bytes, crc32 {exp['image_crc32']})")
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
