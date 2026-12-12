#!/usr/bin/env python3
"""The 256 places of the shift registers, by what a write of S4.4e would meet — docs/s4_plan.md, section 63.

    python3 -B evidence/s4_4e_places_2026-12-12/places.py        (from the tree's root; no board, nothing sent)

Section 63 gave these counts from a scratch pass over the stored map; section 64, point 17, puts the pass on file.
A script and its record, as those of sections 43 to 45 and 50: no tests, no mutants, read by its writer only. It
writes `places.json` and `summary.txt` beside itself. The runs of S4.4e do not rest on it: they are made by
`host/s4_4e_states.py`, which has tests and mutants of its own, and this script ends by holding its own counts
against what that program gives.

From S2.4's map (`evidence/s2_4b_17A6_2026-11-23/srl_map.json`) and the census
(`evidence/s2_2_17A6_2026-11-22/census.json`), and from nothing else:

  A. for each frame and word in which the map has places: how many, whether they read as they are or inverted,
     of which registers, the address the census has after the frame, and how many of them have another place of
     their cell in the frame itself or in the frame after it — the two frames the prober reads back at a write;
  B. the cells by how many places they have;
  C. for each place with another place of its cell: where that one lies, counted in frames of the census from the
     place's own;
  D. the three kinds of section 63: places that read as they are with no other place of their cell in the two
     frames; places that read as they are with one; inverted places.

It reads no bitstream, no database and no report of the vendor's tools.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s4_4e_states  # noqa: E402

SRL_MAP = ROOT / "evidence" / "s2_4b_17A6_2026-11-23" / "srl_map.json"


def main() -> int:
    srl_map = json.loads(SRL_MAP.read_text())
    census = json.loads(s2_2_shares.CENSUS.read_text())
    lay = s2_2_shares.layout(census)
    order = sorted(lay["block0"])
    places = []
    for e in srl_map["entries"]:
        far, word, bit = e["address"].split("/")
        places.append({"frame": int(far, 16), "word": int(word), "bit": int(bit), "cell": e["cell"], "register": e["cell"] // 32, "output": e["cell"] % 32,
                       "inverted": e["inverted"]})
    by_cell = collections.defaultdict(list)
    for p in places:
        by_cell[p["cell"]].append(p)
    after = {far: s2_2_shares.register_after(lay, far, 0) for far in sorted({p["frame"] for p in places})}
    for p in places:
        others = [q for q in by_cell[p["cell"]] if q is not p]
        p["others_in_the_two_frames"] = [q for q in others if q["frame"] in (p["frame"], after[p["frame"]])]
        p["others_at"] = sorted(order.index(q["frame"]) - order.index(p["frame"]) for q in others)

    # A. the rows
    rows = []
    for far, word in sorted({(p["frame"], p["word"]) for p in places}):
        here = [p for p in places if (p["frame"], p["word"]) == (far, word)]
        beside = [p for p in here if p["others_in_the_two_frames"]]
        cells = collections.Counter(p["cell"] for p in here)
        rows.append({"frame": f"{far:#010x}", "word": word, "places": len(here), "inverted": sorted({p["inverted"] for p in here}),
                     "registers": sorted({p["register"] for p in here}), "cells": len(cells), "cells_with_two_places_here": sorted(c for c, n in cells.items() if n > 1),
                     "the_address_after": f"{after[far]:#010x}", "the_address_after_is_the_next_number": after[far] == far + 1,
                     "with_another_place_of_the_cell_in_the_two_frames": len(beside),
                     "their_cells": sorted({p["cell"] for p in beside}),
                     "where_the_other_place_lies": dict(collections.Counter(f"{q['frame']:#010x}" + (" inverted" if q["inverted"] else " as it is")
                                                                            for p in beside for q in p["others_in_the_two_frames"]))})
    # B. the cells by their places
    shapes = collections.Counter((sum(1 for p in ps if not p["inverted"]), sum(1 for p in ps if p["inverted"])) for ps in by_cell.values())
    shape_cells = {f"{a} as it is, {b} inverted": sorted(c for c, ps in by_cell.items() if (sum(1 for p in ps if not p["inverted"]), sum(1 for p in ps if p["inverted"])) == (a, b))
                   for a, b in shapes}
    # C. where the other place of a cell lies, from each place
    apart = collections.Counter((("inverted" if p["inverted"] else "as it is"), d) for p in places for d in p["others_at"])
    # D. the three kinds
    free = [p for p in places if not p["inverted"] and not p["others_in_the_two_frames"]]
    held = [p for p in places if not p["inverted"] and p["others_in_the_two_frames"]]
    inverted = [p for p in places if p["inverted"]]
    kinds = {"as_it_is_with_no_other_place_of_the_cell_in_the_two_frames": {"places": len(free), "by_frame_and_word": dict(collections.Counter(f"{p['frame']:#010x}/{p['word']}" for p in free))},
             "as_it_is_with_another_place_of_the_cell_in_the_frame_after": {"places": len(held), "cells": sorted(p["cell"] for p in held),
                                                                           "by_frame_and_word": dict(collections.Counter(f"{p['frame']:#010x}/{p['word']}" for p in held))},
             "inverted": {"places": len(inverted), "by_frame_and_word": dict(collections.Counter(f"{p['frame']:#010x}/{p['word']}" for p in inverted))}}

    # held against the program that makes the runs
    runs = s4_4e_states.runs(census, srl_map)
    taken = sorted((p["address"], p["word"], p["bit"]) for r in runs for p in r["places"])
    left = sorted((p["address"], p["word"], p["bit"]) for r in runs for p in r["left_out"])
    agrees = (taken == sorted((p["frame"], p["word"], p["bit"]) for p in free) and left == sorted((p["frame"], p["word"], p["bit"]) for p in held))
    record = {"what": "the places of S2.4's map by what a write of S4.4e would meet (docs/s4_plan.md, section 63; section 64, point 17)",
              "from": ["evidence/s2_4b_17A6_2026-11-23/srl_map.json", "evidence/s2_2_17A6_2026-11-22/census.json"],
              "places": len(places), "cells": len(by_cell), "as_they_are": sum(1 for p in places if not p["inverted"]), "inverted": len(inverted),
              "by_frame": dict(collections.Counter(f"{p['frame']:#010x}" + (" inverted" if p["inverted"] else " as it is") for p in places)),
              "rows": rows, "cells_by_their_places": {k: {"cells": len(v), "which": v if len(v) <= 8 else None} for k, v in sorted(shape_cells.items())},
              "where_the_other_place_of_a_cell_lies_in_frames_from_the_place": {f"{kind}, {d:+d}": n for (kind, d), n in sorted(apart.items())},
              "kinds": kinds,
              "the_runs_of_host_s4_4e_states": [{"run": r["run"], "frame": f"{r['address']:#010x}", "word": r["word"], "places": len(r["places"]),
                                                 "left_out": [p["cell"] for p in r["left_out"]]} for r in runs],
              "agrees_with_host_s4_4e_states": agrees}
    (HERE / "places.json").write_text(json.dumps(record, indent=1) + "\n")
    lines = [f"{len(places)} places of {len(by_cell)} cells: {record['as_they_are']} read as they are, {len(inverted)} inverted",
             "by frame: " + "; ".join(f"{k}: {n}" for k, n in sorted(record["by_frame"].items())), ""]
    for r in rows:
        lines.append(f"{r['frame']} word {r['word']}: {r['places']} places, {'inverted' if r['inverted'] == [True] else 'as they are'}, registers {r['registers']}, "
                     f"{r['cells']} cells" + (f" (cells {r['cells_with_two_places_here']} twice)" if r["cells_with_two_places_here"] else "")
                     + f"; after it {r['the_address_after']}" + ("" if r["the_address_after_is_the_next_number"] else " (not the next number)")
                     + f"; with another place of the cell in the two frames: {r['with_another_place_of_the_cell_in_the_two_frames']}"
                     + (f" — {r['where_the_other_place_lies']}" if r["where_the_other_place_lies"] else "")
                     + (f"; cells {r['their_cells']}" if 0 < len(r["their_cells"]) <= 8 else ""))
    lines.append("")
    for k, v in sorted(shape_cells.items()):
        lines.append(f"cells with {k}: {len(v)}" + (f" — {v}" if len(v) <= 8 else ""))
    lines.append("")
    for k, n in record["where_the_other_place_of_a_cell_lies_in_frames_from_the_place"].items():
        lines.append(f"from a place that reads {k} frame(s): {n}")
    lines.append("")
    for k, v in kinds.items():
        lines.append(f"{k}: {v['places']} — {v['by_frame_and_word']}" + (f"; cells {v['cells']}" if "cells" in v else ""))
    lines += ["", "the runs host/s4_4e_states.py makes: " + "; ".join(f"run {r['run']}: {r['frame']} word {r['word']}, {r['places']} places, left out {r['left_out']}"
                                                                    for r in record["the_runs_of_host_s4_4e_states"]),
              f"its places are the first kind and what it leaves out is the second: {agrees}"]
    (HERE / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0 if agrees else 1


if __name__ == "__main__":
    sys.exit(main())
