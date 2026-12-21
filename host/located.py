#!/usr/bin/env python3
"""What part of the bits of the configuration memory this project has located: a count, and no grade.

    located.py            prints the count as JSON

The way of counting was fixed by the owner on 2026-12-21 (docs/s5_plan.md, section 24, point 3, as section 23 has it),
and the count is made again in S6 when block RAM is done:

- **over** the bits of the frames of block types 0 and 1 the census has;
- **located by measurement**: a bit this project found on the device and confirmed there, from the descriptions as they
  are stored — the cells of LUT RAM and the places of the shift registers (S2), the places of the flip-flops (S3), the
  cells of ordinary LUTs (S5). Each bit once: a bit that two descriptions have is counted in the first and said;
- **said by a rule, and not measured**: counted apart. A rule gives a place at every site of a column of sites it was
  measured in; of those places, the ones at sites that were not measured. Nothing here says whether they are right:
  the gradings of S2 and S3 held their rules to the database, and S5's rule is held to it in S6;
- **the check bits** apart: thirteen a frame, whose map is solved (docs/s5_plan.md, section 18); they are no bits of a
  design.

It reads no database and no bitstream, and it changes nothing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
CENSUS = ROOT / "census" / "frame_census_17A6.json"
FRAME_WORDS, WORD_BITS = 101, 32                     # UG470: words of a frame of this family, bits of a word
BLOCKS = (0, 1)                                      # the block types the figure is over: logic and block RAM content
CHECK_BITS = 13                                      # of word 50 of a frame (S5.2)
ROWS_OF_SITES = 100                                  # sites in a column of sites of this part (pl/s2a/slicem_sites.txt; docs/s5_plan.md, section 3)

# The descriptions, in the order in which a bit is counted: what, the file, how its places are read, and how its sites.
MEASURED = (
    ("cells of LUT RAM, one site (S2.3)", EVIDENCE / "s2_3_17A6_2026-11-23" / "ram_map.json", "address"),
    ("cells of LUT RAM, 110 sites (S2.5)", EVIDENCE / "s2_5b_17A6" / "ram_map.json", "address"),
    ("places of the shift registers (S2.4)", EVIDENCE / "s2_4b_17A6_2026-11-23" / "srl_map.json", "address"),
    ("places of flip-flops, one site (S3.3)", EVIDENCE / "s3_3_17A6_2026-12-01" / "ff_map.json", "far"),
    ("places of flip-flops, 222 sites (S3.4)", EVIDENCE / "s3_4_part2_17A6" / "ff_map.json", "far"),
    ("cells of ordinary LUTs (S5.2)", EVIDENCE / "s5_2_17A6" / "table.json", "luts"),
)
# The rules: what, the file, the bits of a site the rule gives a place for, and the descriptions whose sites were measured.
RULES = (
    ("LUT RAM at SLICEM sites (S2.5)", EVIDENCE / "s2_5b_17A6" / "rule.json", 256, (0, 1)),
    ("flip-flops at sites of both kinds (S3.4)", EVIDENCE / "s3_4_part2_17A6" / "rule.json", 8, (3, 4)),
    ("ordinary LUTs at SLICEL sites (S5.2)", EVIDENCE / "s5_2_17A6" / "rule.json", 256, (5,)),
)


def places_of(doc: dict, how: str) -> list[tuple[int, int, int]]:
    """The places a description has, each a frame address, a word and a bit."""
    if how == "luts":
        return [(int(f, 16), int(w), int(b)) for l in doc["luts"] for f, w, b in l["places"]]
    if how == "far":
        return [(int(e["far"], 16), int(e["word"]), int(e["bit"])) for e in doc["entries"]]
    out = []
    for e in doc["entries"]:
        far, word, bit = e["address"].split("/")
        out.append((int(far, 16), int(word), int(bit)))
    return out


def sites_of(doc: dict) -> set[str]:
    """The names of the sites a description measured, as it has them itself."""
    if "luts" in doc:
        return {l["site"] for l in doc["luts"]}
    if "sites" in doc and isinstance(doc["sites"], list):
        return {s["name"] for s in doc["sites"]}
    if "site" in doc and isinstance(doc["site"], dict):
        return {doc["site"]["name"]}
    if "as_the_build_placed_them" in doc:
        return {doc["as_the_build_placed_them"]["site"]}
    return {e["name"] for e in doc["entries"] if "name" in e}


def columns_of(rule: dict) -> set[int]:
    """The columns of sites a rule was measured in: those it names a column of frames for."""
    r = rule.get("rule", rule)
    c = r.get("the_column", {})
    return {int(x) for x in c.get("measured", c) if str(x).isdigit()}


def located(census: dict, docs: list[dict], rules: list[dict]) -> dict:
    frames = sum(1 for e in census["entries"] if e["block_type"] in BLOCKS)
    total = frames * FRAME_WORDS * WORD_BITS
    seen: set[tuple[int, int, int]] = set()
    rows = []
    for (what, _, how), doc in zip(MEASURED, docs):
        places = places_of(doc, how)
        new = set(places) - seen
        rows.append({"what": what, "label": doc.get("label"), "places": len(places), "counted_here": len(new),
                     "already_counted_or_twice_in_it": len(places) - len(new)})
        seen |= new
    said = []
    for (what, _, bits, measured_in), rule in zip(RULES, rules):
        cols = columns_of(rule)
        measured = set().union(*(sites_of(docs[i]) for i in measured_in))
        inside = {s for s in measured if int(s.split("X")[1].split("Y")[0]) in cols}
        sites = len(cols) * ROWS_OF_SITES
        said.append({"what": what, "columns_of_sites_the_rule_was_measured_in": len(cols), "sites_in_them": sites, "of_those_measured": len(inside),
                     "bits_a_site": bits, "places_said_and_not_measured": (sites - len(inside)) * bits})
    n_said = sum(s["places_said_and_not_measured"] for s in said)
    frames_0 = sum(1 for e in census["entries"] if e["block_type"] == 0)
    return {"schema": "located", "schema_version": 1,
            "what": "what part of the bits of the frames of block types 0 and 1 this project has located (docs/s5_plan.md, sections 23 and 24); a count, no grade, made without any database",
            "over": {"block_types": list(BLOCKS), "frames": frames, "words_a_frame": FRAME_WORDS, "bits": total},
            "located_by_measurement": {"bits": len(seen), "of_a_million": round(1e6 * len(seen) / total) if total else None, "by_description": rows},
            "said_by_a_rule_and_not_measured": {"places": n_said, "of_a_million": round(1e6 * n_said / total) if total else None, "by_rule": said,
                                                "what": "places a rule gives at sites of the columns it was measured in that were not measured themselves; whether they are right is not said here"},
            "the_check_bits": {"bits_a_frame": CHECK_BITS, "frames_of_block_type_0": frames_0, "bits": CHECK_BITS * frames_0,
                               "what": "bits 0 to 12 of word 50 of a frame; their map is solved from the frames of block type 0 the device gave. Counted apart: no bits of a design. Of block type 1 nothing is said"}}


def main(argv: list[str]) -> int:
    load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
    print(json.dumps(located(load(CENSUS), [load(f) for _, f, _ in MEASURED], [load(f) for _, f, _, _ in RULES]), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
