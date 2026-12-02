#!/usr/bin/env python3
"""S3.4, part 0: where the flip-flops of the design s3b will show, said before the board is asked — docs/s3_plan.md,
sections 41 and 43.

    s3_4_predict.py            print the prediction (JSON); reads stored results and records only, touches no serial port

Two things are known, both this project's own measurements: the rule the LUT RAM of 110 SLICEM sites obeys (S2.5,
rule.json) and the table of one slice of flip-flops (S3.3, ff_map.json: eight FDRE at SLICE_X10Y77). The prediction
puts the second on the first, and each form of it is checked here against S3.3's site before it is used — so that a
form that does not hold of what it was read from predicts nothing:

    the SLICEM probes   the frame: in the column of the census S2.5 measured for the site's column of sites, in the
                        half S2.5 found for its row, the frame as far into that column as S3.3's frame is into its
                        own. The word: S2.5's rule for the row of the half — two words a row, one word more after
                        row 24. The bit, and which of the row's two words: S3.3's table, by position. The sense:
                        S3.3's, for the sites of FDRE.
    the SLICEL probes   one form only: in the column of the census of the SLICEM site of the X before it, in the
                        same half. Nothing of frame, word or bit.
    the kinds           FDSE, FDCE and FDPE at the same places as FDRE. Their sense is not predicted.
    the kinds driven    after the operation that drives them, every place reads what its site's kind makes it, in
                        the sense the other states give the place. That is asked by part 2's classes themselves — a
                        bit follows a probe through that word or it does not follow — and has no entry here.

What comes out: for each of the 111 SLICEM sites its frame, its two words, and the place of each of its eight
probes; for each of the 111 SLICEL sites the column. It decides nothing: part 1 reads all of block type 0 and part 2
reads wherever part 1 found places, and what the board shows is then held against this, form by form
(`held_by_part_1`, `held_by_part_2`).

No database is read and nothing is graded. Nothing here is general knowledge of the device family: the forms are read
from this project's own results."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s3_4_states as st  # noqa: E402

CENSUS = ROOT / "census" / "frame_census_17A6.json"
RULE = ROOT / "evidence" / "s2_5b_17A6" / "rule.json"                       # the LUT RAM of 110 SLICEM sites: S2.5
FF_MAP = ROOT / "evidence" / "s3_3_17A6_2026-12-01" / "ff_map.json"         # eight FDRE of SLICE_X10Y77: S3.3
ROWS_A_HALF = 50
SENSE_PREDICTED_FOR = "FDRE"                           # the one kind S3.3 measured
LISTED = 32                                            # of what is not where it was said, how many are written out; all are counted


def site_xy(name: str) -> tuple[int, int]:
    m = re.fullmatch(r"SLICE_X(\d+)Y(\d+)", name) if isinstance(name, str) else None
    if not m:
        raise ValueError(f"{name!r} is no name of a site")
    return int(m.group(1)), int(m.group(2))


def columns(census: dict) -> dict[tuple[str, int], list[int]]:
    """The frame addresses of each column of block type 0, by the half and the number the census gives it."""
    out: dict[tuple[str, int], list[int]] = {}
    for e in census["entries"]:
        if e["block_type"] == 0:
            out.setdefault((e["half"], e["column"]), []).append(int(e["far"], 16))
    return {k: sorted(v) for k, v in out.items()}


def forms(rule: dict, ff_map: dict, census: dict) -> dict:
    """The forms, read from S2.5's rule and S3.3's table and held against S3.3's site. Raises ValueError where the
    two do not make forms of the kind section 41 describes — and where either is not made as such a document is."""
    try:
        return _forms(rule, ff_map, census)
    except (KeyError, TypeError, AttributeError, IndexError) as e:
        raise ValueError(f"S2.5's rule and S3.3's table do not make a prediction: they are not made as those two documents are ({type(e).__name__}: {e})") from None


def _forms(rule: dict, ff_map: dict, census: dict) -> dict:
    def no(why: str):
        return ValueError(f"S2.5's rule and S3.3's table do not make a prediction: {why}")
    if not isinstance(rule, dict) or rule.get("schema") != "s2_5_rule" or not isinstance(ff_map, dict) or ff_map.get("schema") != "ff_map":
        raise no("they are not given as those two documents")
    obeyed = rule.get("obeyed_by_every_site_measured") or {}
    if not obeyed.get("the_half") or not obeyed.get("the_word"):
        raise no("the sites S2.5 measured do not obey one rule of the half and one of the word")
    after = rule["the_word"].get("the_one_word_more_after_row")
    if not isinstance(after, list) or len(after) != 1 or type(after[0]) is not int:
        raise no(f"S2.5's rule of the word does not say after which one row the one word more lies: {after!r}")
    halves = {k: v[0] for k, v in rule["the_half"]["rows"].items() if isinstance(v, list) and len(v) == 1}
    if set(halves) != {"0 to 49", "50 to 99"} or len(set(halves.values())) != 2:
        raise no("S2.5's rule of the half does not give each fifty rows one half")
    measured = {}
    for x, c in rule["the_column"]["measured"].items():   # a column of the census for each column of sites: a number where they lie on a line, a list where they do not
        c = c[0] if isinstance(c, list) and len(c) == 1 else c
        if isinstance(c, list) or not str(c).isdigit():
            raise no(f"S2.5 did not find the column of sites {x} in one column of the census")
        measured[int(x)] = int(c)
    cols = columns(census)
    x, y = site_xy((ff_map.get("site") or {}).get("name"))
    entries = ff_map.get("entries")
    if (not isinstance(entries, list) or len(entries) != st.POSITIONS
            or any(not isinstance(e, dict) or type(e.get("probe")) is not int or e["probe"] != k for k, e in enumerate(entries))):
        raise no("S3.3's table does not have the eight probes of one site")
    for e in entries:                                    # `true` is equal to one and is no number of a word or a bit
        if (not isinstance(e.get("far"), str) or not re.fullmatch(r"0x[0-9a-f]{8}", e["far"]) or type(e.get("word")) is not int or e["word"] < 0
                or type(e.get("bit")) is not int or not 0 <= e["bit"] < 32 or type(e.get("inverted")) is not bool or not isinstance(e.get("position"), str)):
            raise no(f"S3.3's table has what is no place for probe {e['probe']}")
    fars = {int(e["far"], 16) for e in entries}
    words = sorted({e["word"] for e in entries})
    if len(fars) != 1 or len(words) != 2 or words[1] != words[0] + 1:
        raise no("S3.3's places are not in one frame and two words next to each other")
    far = fars.pop()
    half = halves["0 to 49" if y < ROWS_A_HALF else "50 to 99"]
    if x not in measured or far not in cols.get((half, measured[x]), []):
        raise no(f"S3.3's frame {far:#010x} is not in the column of the census S2.5 measured for its column of sites, in the half of its row")
    row = y % ROWS_A_HALF
    if words[0] != 2 * row + (1 if row > after[0] else 0):
        raise no(f"S3.3's words {words} are not those S2.5's rule gives row {row} of its half")
    return {"the_half": halves, "the_column": {str(k): v for k, v in sorted(measured.items())},
            "the_frame": {"of_its_column": cols[(half, measured[x])].index(far), "frames_of_that_column": len(cols[(half, measured[x])])},
            "the_word": {"words_a_row": 2, "one_word_more_after_row": after[0]},
            "the_table": [{"position": e["position"], "word_of_the_row_s_two": e["word"] - words[0], "bit": e["bit"], "inverted": e["inverted"]} for e in entries],
            "read_from": {"site": ff_map["site"]["name"], "primitive": ff_map["site"]["primitive"], "frame": f"{far:#010x}", "words": words}}


def predict(design: Path = st.DESIGN, rule: Path = RULE, ff_map: Path = FF_MAP, census: Path = CENSUS) -> dict:
    d, c = json.loads(design.read_text()), json.loads(census.read_text())
    f = forms(json.loads(rule.read_text()), json.loads(ff_map.read_text()), c)
    cols = columns(c)
    positions = d["probes"]["positions"]
    if [t["position"] for t in f["the_table"]] != positions:
        raise ValueError("S3.3's table and the design do not name the eight positions alike")
    st.sites(d)
    sites = []
    for a in d["probes"]["at"]:
        x, y = site_xy(a["name"])
        slicem = a["kind_of_site"] == "SLICEM"
        half = f["the_half"]["0 to 49" if y < ROWS_A_HALF else "50 to 99"]
        column = f["the_column"].get(str(x if slicem else x - 1))
        if column is None or (half, column) not in cols:
            raise ValueError(f"{a['name']}: the forms give it no column of the census")
        its = cols[(half, column)]
        said: dict = {"site": a["site"], "name": a["name"], "kind_of_site": a["kind_of_site"], "primitive": a["primitive"], "half": half, "census_column": column}
        if not slicem:
            said.update(frames_of_the_column=[f"{its[0]:#010x}", f"{its[-1]:#010x}"])
        else:
            if len(its) != f["the_frame"]["frames_of_that_column"]:
                raise ValueError(f"{a['name']}: its column of the census has {len(its)} frames, not the {f['the_frame']['frames_of_that_column']} of the column S3.3's frame lies in")
            row = y % ROWS_A_HALF
            first = 2 * row + (1 if row > f["the_word"]["one_word_more_after_row"] else 0)
            far = its[f["the_frame"]["of_its_column"]]
            said.update(row_of_its_half=row, frame=f"{far:#010x}", words=[first, first + 1],
                        probes=[{"probe": st.POSITIONS * a["site"] + k, "position": t["position"], "far": f"{far:#010x}", "word": first + t["word_of_the_row_s_two"],
                                 "bit": t["bit"], "inverted": t["inverted"] if a["primitive"] == SENSE_PREDICTED_FOR else None}
                                for k, t in enumerate(f["the_table"])])
        sites.append(said)
    known = next(s for s in sites if s["name"] == f["read_from"]["site"])
    if [(p["far"], p["word"], p["bit"], p["inverted"]) for p in known["probes"]] != [(e["far"], e["word"], e["bit"], e["inverted"]) for e in json.loads(ff_map.read_text())["entries"]]:
        raise ValueError("for the one site already measured the forms do not give the places S3.3 found")
    return {"schema": "s3_4_prediction", "schema_version": 1, "label": "closed-book in its programs",
            "what": "where the captured state of the flip-flops of the probe design s3b would read in configuration memory, if the rule S2.5 found for "
                    "LUT RAM and the table S3.3 found for one slice carry to other sites (docs/s3_plan.md, section 41, part 0). A prediction made "
                    "before the board was asked; it decides nothing.",
            "from": {"the_rule_of_s2_5": str(rule.relative_to(ROOT)), "the_table_of_s3_3": str(ff_map.relative_to(ROOT)), "census": str(census.relative_to(ROOT)),
                     "design": str(design.relative_to(ROOT))},
            "forms": f,
            "says": {"of_the_slicem_probes": "the frame, the word, the bit of each; the sense of those of FDRE",
                     "of_the_slicel_probes": "the column of the census, and nothing of frame, word or bit",
                     "of_the_kinds": "FDSE, FDCE and FDPE at the places FDRE would have; their sense is not predicted",
                     "of_the_kinds_driven": "after that operation every place reads what its site's kind makes it, in the sense the other states give the place; "
                                            "asked by part 2's classes, not by an entry here"},
            "sites": sites, "slicem_sites": sum(1 for s in sites if "probes" in s), "slicel_sites": sum(1 for s in sites if "probes" not in s),
            "places": sum(len(s.get("probes", [])) for s in sites),
            "frames_with_places": sorted({s["frame"] for s in sites if "frame" in s})}


def sites_said(prediction) -> list[dict]:
    """The sites of a prediction, where it is made as part 0 writes one; ValueError where it is not. Asked before
    anything is held against it: a prediction that is not of that form is said to be so, and holds nothing."""
    def no(why: str):
        return ValueError(f"the prediction is not made as part 0 writes it: {why}")
    if not isinstance(prediction, dict) or not isinstance(prediction.get("sites"), list):
        raise no("it has no list of sites")
    for s in prediction["sites"]:
        if (not isinstance(s, dict) or type(s.get("site")) is not int or not 0 <= s["site"] < st.SITES or not isinstance(s.get("name"), str)
                or not isinstance(s.get("primitive"), str) or not isinstance(s.get("half"), str) or type(s.get("census_column")) is not int):
            raise no(f"{str(s)[:80]} is no site with its kind of flip-flop, its half and its column of the census")
        if "probes" not in s:
            continue
        its = s["probes"]
        if not isinstance(its, list) or len(its) != st.POSITIONS:
            raise no(f"{s['name']} has not the eight probes of a site")
        for j, p in enumerate(its):
            if (not isinstance(p, dict) or type(p.get("probe")) is not int or p["probe"] != st.POSITIONS * s["site"] + j
                    or not isinstance(p.get("far"), str) or not re.fullmatch(r"0x[0-9a-f]{8}", p["far"]) or type(p.get("word")) is not int or p["word"] < 0
                    or type(p.get("bit")) is not int or not 0 <= p["bit"] < 32 or "inverted" not in p or (p["inverted"] is not None and type(p["inverted"]) is not bool)):
                raise no(f"{s['name']} has what is no place for its probe {j}")
    if len({s["site"] for s in prediction["sites"]}) != len(prediction["sites"]):
        raise no("a site is in it twice")
    return prediction["sites"]


def places(prediction: dict) -> dict[tuple[int, int, int], tuple[int, bool | None]]:
    """The prediction of the SLICEM probes as places: (frame address, word, bit) -> (probe, the sense said — None
    where none was)."""
    return {(int(p["far"], 16), p["word"], p["bit"]): (p["probe"], p["inverted"]) for s in sites_said(prediction) for p in s.get("probes", [])}


def slicel_columns(prediction: dict) -> dict[tuple[str, int], int]:
    """The prediction of the SLICEL probes: (half, column of the census) -> how many probes it says lie there."""
    out: dict[tuple[str, int], int] = {}
    for s in sites_said(prediction):
        if "probes" not in s:
            out[(s["half"], s["census_column"])] = out.get((s["half"], s["census_column"]), 0) + st.POSITIONS
    return out


def column_of(census: dict) -> dict[int, tuple[str, int]]:
    return {far: k for k, fars in columns(census).items() for far in fars}


def held_by_part_1(prediction: dict, found: list[dict], census: dict) -> dict:
    """What part 1 found, held against the prediction made before the board was asked. Part 1 has places and their
    sense and does not know which probe a place is; so of the SLICEM form it can say whether each place said is a
    candidate, and of the SLICEL form whether the candidates that are no such place lie in the columns said."""
    said, cols, where = places(prediction), slicel_columns(prediction), column_of(census)
    got = {(int(e["far"], 16), e["word"], e["bit"]): e["inverted"] for e in found}
    missing = sorted(p for p in said if p not in got)
    other_sense = sorted(p for p, (_, inv) in said.items() if p in got and inv is not None and got[p] != inv)
    rest = sorted(p for p in got if p not in said)
    by_column: dict[tuple[str, int], int] = {}
    for p in rest:
        by_column[where.get(p[0])] = by_column.get(where.get(p[0]), 0) + 1
    outside = sum(n for k, n in by_column.items() if k not in cols)
    name = lambda p: {"far": f"{p[0]:#010x}", "word": p[1], "bit": p[2]}   # noqa: E731
    hit = not missing and not other_sense and not outside and by_column == cols
    return {"slicem": {"places_said": len(said), "candidates_among_them": len(said) - len(missing), "not_candidates": len(missing),
                       "not_candidates_listed": [dict(name(p), probe=said[p][0]) for p in missing[:LISTED]],
                       "sense_said_for": sum(1 for _, inv in said.values() if inv is not None), "in_the_other_sense": len(other_sense),
                       "in_the_other_sense_listed": [dict(name(p), probe=said[p][0]) for p in other_sense[:LISTED]]},
            "slicel": {"candidates_that_are_no_place_said": len(rest), "in_the_columns_said": len(rest) - outside, "outside_them": outside,
                       "by_column": [{"half": k[0], "census_column": k[1], "said": cols.get(k, 0), "found": by_column.get(k, 0)} if k is not None else
                                     {"half": None, "census_column": None, "said": 0, "found": by_column[k]}
                                     for k in sorted(set(cols) | set(by_column), key=lambda k: (k is None, k))]},
            "says": ("hit: every place said for a SLICEM probe is a candidate, those of FDRE in the sense said, and the other candidates lie in the columns said for "
                     "the SLICEL probes, as many in each as it has probes" if hit else
                     f"miss: {len(missing)} of {len(said)} places said for the SLICEM probes are no candidates, {len(other_sense)} are in the other sense, and "
                     f"{outside} of the {len(rest)} other candidates lie outside the columns said for the SLICEL probes"
                     + ("" if outside or by_column == cols else "; the columns said do not each have as many as their probes"))}


def held_by_part_2(prediction: dict, table: dict[int, dict], census: dict) -> dict:
    """What part 2 found, held against the prediction, probe by probe. `table`: probe -> its place, as the chain of
    part 2 has it ("far", "word", "bit", "inverted")."""
    where = column_of(census)
    by_kind: dict[str, dict] = {}
    not_there: list[dict] = []
    slicel = {"probes": 0, "found": 0, "in_the_column_said": 0}
    slicem = {"probes": 0, "found": 0, "at_the_place_said": 0, "sense_said_for": 0, "in_the_sense_said": 0}
    for s in sites_said(prediction):
        k = by_kind.setdefault(s["primitive"], {"slicem_probes": 0, "at_the_place_said": 0, "inverted": 0, "as_it_is": 0})
        for j in range(st.POSITIONS):
            p = st.POSITIONS * s["site"] + j
            e = table.get(p)
            if e is not None:
                k["inverted" if e["inverted"] else "as_it_is"] += 1
            if "probes" not in s:
                slicel["probes"] += 1
                slicel["found"] += e is not None
                if e is not None and where.get(int(e["far"], 16)) == (s["half"], s["census_column"]):
                    slicel["in_the_column_said"] += 1
                elif e is not None:
                    not_there.append({"probe": p, "site": s["name"], "said": f"column {s['census_column']} of the half {s['half']}", "found": {"far": e["far"], "word": e["word"], "bit": e["bit"]}})
                continue
            said = s["probes"][j]
            slicem["probes"] += 1
            k["slicem_probes"] += 1
            slicem["found"] += e is not None
            if said["inverted"] is not None:             # counted whether or not the probe has a place: of how many a sense was said
                slicem["sense_said_for"] += 1
            if e is None:
                continue
            if (e["far"], e["word"], e["bit"]) == (said["far"], said["word"], said["bit"]):
                slicem["at_the_place_said"] += 1
                k["at_the_place_said"] += 1
            else:
                not_there.append({"probe": p, "site": s["name"], "said": {"far": said["far"], "word": said["word"], "bit": said["bit"]},
                                  "found": {"far": e["far"], "word": e["word"], "bit": e["bit"]}})
            if said["inverted"] is not None:
                slicem["in_the_sense_said"] += e["inverted"] == said["inverted"]
    hit = (slicem["at_the_place_said"] == slicem["probes"] and slicem["in_the_sense_said"] == slicem["sense_said_for"]
           and slicel["in_the_column_said"] == slicel["probes"])
    return {"slicem": slicem, "slicel": slicel, "by_kind": {k: v for k, v in sorted(by_kind.items())},
            "not_where_it_said": len(not_there), "not_where_it_said_listed": not_there[:LISTED],
            "says": ("hit: every SLICEM probe is at the place said, those of FDRE in the sense said, and every SLICEL probe is in the column said" if hit else
                     f"miss: {slicem['at_the_place_said']} of {slicem['probes']} SLICEM probes are at the place said, "
                     f"{slicem['in_the_sense_said']} of {slicem['sense_said_for']} in the sense said, and {slicel['in_the_column_said']} of {slicel['probes']} SLICEL probes "
                     "are in the column said")}


def main(argv: list[str]) -> int:
    print(json.dumps(predict(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
