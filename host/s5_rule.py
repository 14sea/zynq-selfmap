#!/usr/bin/env python3
"""S5: how the place of an ordinary LUT's cells depends on its site, as the sites probed show it; and the prediction held
to it, form by form — docs/s5_plan.md, sections 4, 5 and 11.

    s5_rule.py <table.json>            print the rule and what the prediction came to (JSON); touches no serial port

Asked of the table of S5.2 — 128 sites, 512 LUTs — and of nothing else but the census:

    the LUT          do its 64 cells lie in one half of one word of four frames next to each other, and at the same frame
                     of the four and the same bit of the half for an address at every LUT (the moves, as measured here)
    the position     does the position A to D say the same of the word of the site's two and the half at every site
    the half         is the half of the device the same for the rows 0 to 49, and for 50 to 99
    the column       does a column of sites lie in one column of the census
    the word         does the row of the half give the site's two words, the same in every column and both halves
    the frames       how far into its column the lowest of the four lies. **Named by two things asked apart**: whether the
                     number of the site's column is even or odd, and whether the other column of its pair (2n, 2n + 1) is
                     one of SLICEM sites. S3 named a rule by the kind of site where the place in the pair decided.

A form that some site does not obey is said to be not obeyed, with the sites; it is not mended. For a site that was not
probed all of this is what the rule says, and nothing here has shown it.

`held`: the prediction, form by form: of how many LUTs it said something, and at how many it was so.

No database is read and nothing is graded. Nothing here is general knowledge of the device family."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s2_2_shares  # noqa: E402
import s5_states as st  # noqa: E402
from s5_predict import ROWS_A_HALF, columns, site_xy  # noqa: E402

PREDICTION = ROOT / "evidence" / "s5_prediction_2026-12-15" / "prediction.json"
SLICEM_SITES = ROOT / "pl" / "s2a" / "slicem_sites.txt"     # the sites of that kind, as Vivado listed them for the part
POSITIONS = ("A6LUT", "B6LUT", "C6LUT", "D6LUT")
LISTED = 32


def slicem_columns(text: str) -> set[int]:
    return {site_xy(x)[0] for x in text.split() if x.startswith("SLICE_X")}


def laid_out(places: list[tuple[int, int, int]]) -> dict | None:
    """One LUT: its lowest frame, its word, the lowest bit of its half word, and where each address lies in them; None
    if its cells do not lie in one half word of four frames next to each other."""
    fars, words, halves = {p[0] for p in places}, {p[1] for p in places}, {p[2] // 16 for p in places}
    low = min(fars, default=0)
    if len(places) != st.DEPTH or fars != {low + f for f in range(4)} or len(words) != 1 or len(halves) != 1 or len(set(places)) != st.DEPTH:
        return None
    half = halves.pop()
    return {"lowest": low, "word": words.pop(), "lowest_bit": 16 * half, "moves": [(far - low, bit - 16 * half) for far, _, bit in places]}


def of_one_column(places: list[tuple[int, int, int]], where: dict) -> dict | None:
    """One LUT laid out so, its four frames in one column of the census (`where`: of each address the column, and how far into it)."""
    got = laid_out(places)
    return got if got and len({where[far][0] if far in where else None for far in range(got["lowest"], got["lowest"] + 4)}) == 1 and got["lowest"] in where else None


def rule(table: dict, census: dict, slicem: set[int]) -> dict:
    """What the LUTs of a table obey. `slicem`: the numbers of the columns of SLICEM sites."""
    cols = columns(census)
    where = {far: (key, at) for key, fars in cols.items() for at, far in enumerate(fars)}
    luts, not_laid_out = [], []
    for e in table["luts"]:
        got = of_one_column([(int(f, 16), w, b) for f, w, b in e["places"]], where)
        if got is None:
            not_laid_out.append(e["lut"]); continue
        x, y = site_xy(e["site"])
        (half, column), at = where[got["lowest"]]
        luts.append({**got, "lut": e["lut"], "site": e["site"], "x": x, "y": y, "position": e["position"], "inverted": len(e["inverted"]), "half": half, "column": column, "at": at})
    out: dict = {"luts": len(table["luts"]), "luts_not_laid_out_so": not_laid_out[:LISTED], "obeyed": {"the_lut": not not_laid_out and bool(luts)}}
    if not luts:
        return {**out, "one_rule": False}
    moves = luts[0]["moves"]
    other = [l["lut"] for l in luts if l["moves"] != moves]
    out["the_moves"] = [list(m) for m in moves]
    out["luts_with_other_moves"] = other[:LISTED]
    out["obeyed"]["the_moves"] = not other
    by_site: dict[str, list[dict]] = {}
    for l in luts:
        by_site.setdefault(l["site"], []).append(l)
    first = {s: min(l["word"] for l in its) for s, its in by_site.items()}

    for name, key, value in (
            ("the_position", lambda l: l["position"], lambda l: (l["word"] - first[l["site"]], l["lowest_bit"])),
            ("the_half", lambda l: "0 to 49" if l["y"] < ROWS_A_HALF else "50 to 99", lambda l: l["half"]),
            ("the_column", lambda l: l["x"], lambda l: l["column"]),
            ("the_word", lambda l: l["y"] % ROWS_A_HALF, lambda l: first[l["site"]]),
            ("the_frames_by_the_place_in_the_pair", lambda l: "odd" if l["x"] % 2 else "even", lambda l: l["at"]),
            ("the_frames_by_the_pair_as_well", lambda l: ("odd" if l["x"] % 2 else "even") + (", beside a SLICEM column" if l["x"] ^ 1 in slicem else ", in a pair of SLICEL columns"),
             lambda l: l["at"])):
        pairs: dict = {}
        for l in luts:
            pairs.setdefault(key(l), set()).add(value(l))
        out[name] = {str(k): sorted(list(x) if isinstance(x, tuple) else x for x in v) for k, v in sorted(pairs.items())}
        out["obeyed"][name] = all(len(v) == 1 for v in pairs.values())
    extra = sorted(r for r in range(ROWS_A_HALF - 1) if out["obeyed"]["the_word"] and str(r) in out["the_word"] and str(r + 1) in out["the_word"]
                   and out["the_word"][str(r + 1)][0] - out["the_word"][str(r)][0] == 3)
    out["one_word_more_after_row"] = extra
    out["cells_inverted"] = sum(l["inverted"] for l in luts)
    out["one_rule"] = all(out["obeyed"].values())
    return out


def held(table: dict, prediction: dict, census: dict) -> dict:
    """The prediction against the table: for each form how many LUTs it spoke of, and at how many it was so."""
    cols = columns(census)
    where = {far: (key, at) for key, fars in cols.items() for at, far in enumerate(fars)}
    said = {p["lut"]: p for p in prediction["luts"]}
    moves = [tuple(m) for m in prediction["forms"]["the_moves"]]
    score = {name: {"said_of": 0, "so": 0, "not_so": []} for name in ("the_half", "the_column", "the_word", "the_half_word", "the_moves", "not_the_memories_frames", "as_it_is")}

    def count(name: str, lut: int, so: bool) -> None:
        score[name]["said_of"] += 1
        score[name]["so"] += so
        if not so and len(score[name]["not_so"]) < LISTED:
            score[name]["not_so"].append(lut)
    for e in table["luts"]:
        p, got = said[e["lut"]], of_one_column([(int(f, 16), w, b) for f, w, b in e["places"]], where)
        half, column = where[got["lowest"]][0] if got else (None, None)
        count("the_half", e["lut"], half == p["half"])
        count("the_word", e["lut"], bool(got) and got["word"] == p["word"])
        count("the_half_word", e["lut"], bool(got) and got["lowest_bit"] == p["lowest_bit"])
        count("the_moves", e["lut"], bool(got) and got["moves"] == moves)
        count("as_it_is", e["lut"], not e["inverted"])
        if p["column"] is not None:
            count("the_column", e["lut"], column == p["column"])
            first = p["not_the_lowest_frame_of_its_column"]   # the neighbour's memories have four frames from this one on, in the column said: none of the four is the LUT's
            theirs = set(cols[(p["half"], p["column"])][first:first + 4])
            count("not_the_memories_frames", e["lut"], bool(got) and not theirs & set(range(got["lowest"], got["lowest"] + 4)))
    return score


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__); return 2
    table, census = json.loads(Path(argv[1]).read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    print(json.dumps({"schema": "s5_rule", "schema_version": 1, "label": "half-open", "design": table.get("design"),
                      "what": "how the place of an ordinary LUT's cells depends on its site, as the sites probed by the design s5a show it (docs/s5_plan.md, section 4); for "
                              "every other site this is what the rule says, and nothing here has shown it",
                      "rule": rule(table, census, slicem_columns(SLICEM_SITES.read_text())), "the_prediction": held(table, json.loads(PREDICTION.read_text()), census)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
