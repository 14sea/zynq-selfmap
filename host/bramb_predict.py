#!/usr/bin/env python3
"""BRAM.5: how the cells of the design bram_b are expected to lie on those of bram_a, said before its bitstream goes
to the card — docs/bram_plan.md, sections 23 and 25.

    bramb_predict.py         print the prediction (JSON); reads stored results and records only, touches no serial port

It rests on the table of BRAM.2 (evidence/bram_2_17A6): the place of every cell of the design bram_a, whose memories
are whole sites with words of 36 bits. Form by form:

    the pair       two memories of 18 Kb where one of 36 Kb is: the halves the tool names RAMB18_XxY(2y) and
                   RAMB18_XxY(2y + 1) have their cells where the site it names RAMB36_XxYy has its. Nothing this
                   project measured says so; it rests on the names, and on the part having 120 sites of the one kind
                   and 60 of the other
    the split      in the table, at every address of every site, the cell of bit b + 16 of the word lies eight bits
                   above the cell of bit b in the same word of the same frame (b below 16), and so do the cells of
                   bits 34 and 32, and 35 and 33. A word of 36 bits is laid out as two of 18, side by side: bits 0 to
                   15 with 32 and 33, and bits 16 to 31 with 34 and 35
    the order      which of the two is which half rests on their order and on nothing else: the half with the lower
                   number has the lower bits
    the bits       within a half the sixteen data bits in their order, then the two parity bits in theirs
    the address    a word of a half at the address the site's word has
    the sense      as the table has each place

    the outputs    BRAM.1 to BRAM.4 (sections 15 to 21): an output of a memory moved while frames were read, and
                   what it then showed was a word of that memory. So, for the three parts of BRAM.9: the halves that
                   by the forms above have a cell in a frame the part reads — theirs are the outputs of port A that
                   can move there, and no other's. Of port B nothing was measured and nothing is said

It decides nothing: no program that finds the cells reads this, and what is found is held against it afterwards, form
by form. No database is read and nothing is graded."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bram_decode  # noqa: E402
import bramb_states as st  # noqa: E402

CENSUS = ROOT / "census" / "frame_census_17A6.json"
DESIGN = ROOT / "pl" / "bram_b" / "design.json"
DESIGN_A = ROOT / "pl" / "bram_a" / "design.json"
TABLE_A = ROOT / "evidence" / "bram_2_17A6"
APART = 8                                                             # how many bits of a frame's word lie between the two cells of a pair
PAIRS = tuple((b, b + 16) for b in range(16)) + ((32, 34), (33, 35))  # the bits of a site's word that lie so, the lower first


def xy(name: str, kind: str) -> tuple[int, int]:
    m = re.fullmatch(kind + r"_X(\d+)Y(\d+)", name) if isinstance(name, str) else None
    if not m:
        raise ValueError(f"{name!r} is no name of a site of the kind {kind}")
    return int(m[1]), int(m[2])


def pairs_held(design_a: dict, table) -> int:
    """How many pairs of cells of the table lie as the split says; anything else is refused."""
    ram = design_a["ram"]
    width, n = ram["width"], len(ram["sites"]) * ram["words"]
    if width != 36 or len(table) != n * width:
        raise ValueError("the table is not one of memories with words of 36 bits")
    for word in range(n):
        at = word * width
        for low, high in PAIRS:
            a, b = table[at + low], table[at + high]
            if a == bram_decode.NO_PLACE or b - a != APART << 1 or (a >> 1 & 31) + APART > 31:
                site, address = divmod(word, ram["words"])
                raise ValueError(f"site {site}, address {address}: the cell of bit {high} does not lie {APART} bits above that of bit {low} in one word of one frame")
    return n * len(PAIRS)


def predict(design: dict, design_a: dict, table, census: dict, sha256: str) -> dict:
    ram, wide = design["ram"], design_a["ram"]
    if (ram["width"], ram["data_bits"], ram["words"]) != (18, 16, wide["words"]) or len(ram["halves"]) != 2 * len(wide["sites"]):
        raise ValueError("the design has not two memories of 18 bits for each of the other's of 36, with as many words")
    held = pairs_held(design_a, table)
    number = {xy(h["name"], "RAMB18"): k for k, h in enumerate(ram["halves"])}
    if len(number) != len(ram["halves"]):
        raise ValueError("a half is named twice")
    sites, of_site = [], {}
    for s, site in enumerate(wide["sites"]):
        x, y = xy(site["name"], "RAMB36")
        if (x, 2 * y) not in number or (x, 2 * y + 1) not in number:
            raise ValueError(f"{site['name']}: the design has no halves RAMB18_X{x}Y{2 * y} and RAMB18_X{x}Y{2 * y + 1}")
        pair = [number[(x, 2 * y)], number[(x, 2 * y + 1)]]
        of_site[s] = pair
        sites.append({"site": site["name"], "halves": [ram["halves"][h]["name"] for h in pair], "halves_by_number": pair})
    if sorted(h for pair in of_site.values() for h in pair) != list(range(len(ram["halves"]))):
        raise ValueError("the halves are not each of one site")
    rule = [{"bit_of_the_site": b, "which_half": int(b >= 34 or 16 <= b < 32), "address_less_the_site_s": 0,
             "bit_of_the_half": b % 16 if b < 32 else 16 + (b - 32) % 2} for b in range(wide["width"])]
    # the outputs: which halves have, by the forms above, a cell in a frame each part of BRAM.9 reads
    a_site = wide["words"] * wide["width"]
    frames_of = [set() for _ in wide["sites"]]
    for i, p in enumerate(table):
        frames_of[i // a_site].add(p >> 13)
    with_cells = sorted(set().union(*frames_of))
    parts = []
    for run in st.runs(9, design, census, {"frames_with_candidates": [f"{far:#010x}" for far in with_cells]}):
        read = {far + j for far, n in run["reads"] for j in range(n)}
        there = sorted(h for s, fs in enumerate(frames_of) if fs & read for h in of_site[s])
        parts.append({"part": run["part"], "reads": len(run["reads"]), "first_frame": f"{run['reads'][0][0]:#010x}", "frames": len(read),
                      "halves_with_a_cell_in_a_frame_read": there})
    return {"schema": "bramb_prediction", "schema_version": 1, "label": "closed-book in its programs", "design": design["name"],
            "what": "how the cells of the block RAMs of 18 Kb of the design are expected to lie on the cells of the block RAMs of 36 Kb of the design "
                    f"{design_a['name']}, whose places are known (the table of BRAM.2); and which outputs can move in BRAM.9. Said before the design was on a "
                    "card or a board; no program that finds the cells reads this",
            "rests_on": {"the_table_of_bram_2_sha256": sha256, "pairs_of_cells_that_lie_as_the_split_says": held, "of": held},
            "forms": {"the pair": "the halves RAMB18_XxY(2y) and RAMB18_XxY(2y + 1) have their cells where the site RAMB36_XxYy has its",
                      "the split": "bits 0 to 15, 32 and 33 of a site's word are one half; bits 16 to 31, 34 and 35 the other",
                      "the order": "the half with the lower number has the lower bits",
                      "the bits": "within a half the sixteen data bits in their order, then the two parity bits in theirs",
                      "the address": "a word of a half at the address the site's word has",
                      "the sense": "as the table has each place",
                      "the outputs": "in BRAM.9 an output of port A moves only where its half has a cell in a frame the part reads"},
            "not_said": ["whether an output of port B moves", "which of the halves that can move does", "what the sweep of BRAM.9s finds",
                         "anything of bit 5: that is said read by read, from the table of BRAM.7 and the map of S5, before BRAM.10"],
            "rule": rule, "sites": sites, "the_outputs": parts}


def main() -> int:
    design_a = json.loads(DESIGN_A.read_text())
    said = json.loads((TABLE_A / "table.json").read_text())
    raw = (TABLE_A / said["table"]["file"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != said["table"]["sha256"]:
        print("REFUSED: the table of BRAM.2 is not the file its description names"); return 2
    table = bram_decode.table_from([int(f, 16) for f in said["frames"]], raw, design_a)
    print(json.dumps(predict(json.loads(DESIGN.read_text()), design_a, table, json.loads(CENSUS.read_text()), said["table"]["sha256"]), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
