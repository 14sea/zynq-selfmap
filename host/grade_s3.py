#!/usr/bin/env python3
"""After the fact: hold the descriptions of S3 against prjxray-db (docs/s3_plan.md, section 53).

Not part of any judge and of no chain: it was written after every run of S3 was stored, judged and committed, and after
section 53 had said what it compares. It reads the descriptions as they are stored and changes none of them. A
disagreement is a finding, not a failure of S3: the database is one more witness, not the answer.

    grade_s3.py [<the database's directory of the family>]

Graded: the flip-flops of S3.3 (8 at one site) and of S3.4 (1,776 at 222 sites, two kinds of site), the sense in
which a place reads as loaded, and the rule of S3.4 part by part — at the sites measured, and at every other site of
those kinds the database has.

How the database's numbers are read is S2's grading's (`host/grade_s2.py`, whose reading of tiles and lines this
takes): a tile has a first frame address and a first word; a line gives a frame of the tile and a bit counted from
the tile's first word, 32 to a word, bit 0 the least significant. Other readings are counted and named; none is taken
as agreement. The line of a position's initial value is taken to be the one named `<key>.<position>.ZINI`, set where
the initial value is zero, as the database's documentation names it.

It parses no bitstream and reads no report of Vivado; the names of sites and of positions are the builds' records.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import grade_s2  # noqa: E402  (S2's grading: the database's tiles and lines, and how their numbers are read)
import s2_2_shares  # noqa: E402  (the project's own reading of its census: in which column an address lies)
from grade_s2 import BUS, DEFAULT_DB, DEVICE, READINGS, SHOWN, said, xy  # noqa: E402

KINDS = ("SLICEM", "SLICEL")                         # the database's names for the kinds of site S3 probed
INITIAL = "ZINI"                                     # the database's name for the line of a flip-flop's initial value
EVIDENCE = ROOT / "evidence"
S3_3 = EVIDENCE / "s3_3_17A6_2026-12-01" / "ff_map.json"
S3_4 = EVIDENCE / "s3_4_part2_17A6" / "ff_map.json"
RULE = EVIDENCE / "s3_4_part2_17A6" / "rule.json"
S2_5_RULE = EVIDENCE / "s2_5b_17A6" / "rule.json"
CENSUS = ROOT / "census" / "frame_census_17A6.json"
S3A = ROOT / "pl" / "s3a" / "build.json"
S3B = ROOT / "pl" / "s3b" / "build.json"


class Database(grade_s2.Database):
    """S2's reading of the database, over the types of tile that hold either kind of site S3 probed."""

    @classmethod
    def read(cls, root: Path, device: str = DEVICE) -> "Database":
        grid = root / device / "tilegrid.json"
        tiles = json.loads(grid.read_text())
        kinds = sorted({t["type"] for t in tiles.values() if set(t.get("sites", {}).values()) & set(KINDS)})
        files = {k: root / f"segbits_{k.lower()}.db" for k in kinds}
        db = cls(tiles, {k: f.read_text() for k, f in files.items()})
        db.files = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest() for f in [grid, *files.values()]}
        return db

    def initial(self, kind: str, key: str) -> dict[str, tuple[int, int, str]]:
        """Position -> (frame of the tile, bit of the tile, the line's name), for the lines of an initial value."""
        out = {}
        for feature, bits in self.lines.get(kind, []):
            m = re.fullmatch(re.escape(key) + r"\.([A-D]5?FF)\.(\w+)", feature)
            if m and m.group(2) == INITIAL and len(bits) == 1 and not bits[0][2]:
                out[m.group(1)] = (bits[0][0], bits[0][1], feature)
        return out

    def flip_flops(self, site: str) -> dict[str, tuple[int, int, int]]:
        """Position -> frame address, word, bit; empty where the database has no such site or lines."""
        t = self.tile(site)
        if t is None:
            return {}
        out = {}
        for pos, (frame, bit, _) in self.initial(t["type"], self.key(site)).items():
            p = self.where(site, frame, bit)
            if p is not None:
                out[pos] = p
        return out

    def sites_of(self, kinds=KINDS) -> list[str]:
        return sorted((s for s, t in self.tile_of.items() if self.tiles[t]["sites"][s] in kinds), key=xy)


# ---------------------------------------------------------------- the descriptions, as lists of flip-flops

def entries_of(doc: dict, build: dict, site: str | None = None) -> tuple[list[dict], list[str]]:
    """Each entry of a map, its site and position as the build's record of its cell has them. S3.3's map names its one
    site once; S3.4's names it in every entry. Where the map's names are not the build's, that is listed."""
    out, odd = [], []
    for e in doc["entries"]:
        placed = build["probes"].get(e["cell"])
        if placed is None:
            odd.append(f"probe {e['probe']}: the build has no cell {e['cell']}")
            continue
        named = (e.get("name", site), e["position"])
        if named != (placed["site"], placed["bel"]):
            odd.append(f"probe {e['probe']}: the map names {named[0]} {named[1]}, the build placed it at {placed['site']} {placed['bel']}")
        out.append({"probe": e["probe"], "site": placed["site"], "position": placed["bel"],
                    "kind_of_site": e.get("kind_of_site", "SLICEM"), "primitive": placed["primitive"],
                    "place": (int(e["far"], 16), int(e["word"]), int(e["bit"])),
                    "initial_value": e["initial_value"], "as_loaded": e["as_loaded"], "inverted": bool(e["inverted"])})
    return out, sorted(odd)


# ---------------------------------------------------------------- comparisons 1 and 2: the flip-flops

def grade_ffs(entries: list[dict], db: Database) -> dict:
    sites = sorted({e["site"] for e in entries}, key=xy)
    ffs = {s: db.flip_flops(s) for s in sites}
    out: dict = {"entries": len(entries), "sites": len(sites), "agree": 0, "differ": 0,
                 "sites_the_database_does_not_have": [s for s in sites if db.tile(s) is None],
                 "entries_the_database_has_no_line_for": 0, "differences": [], "by_kind": {}}
    for e in entries:
        want = ffs[e["site"]].get(e["position"])
        good = want == e["place"]
        out["agree" if good else "differ"] += 1
        out["entries_the_database_has_no_line_for"] += want is None
        k = out["by_kind"].setdefault(f"{e['kind_of_site']}, {e['primitive']}", {"entries": 0, "agree": 0})
        k["entries"] += 1
        k["agree"] += good
        if not good and len(out["differences"]) < SHOWN:
            out["differences"].append({"probe": e["probe"], "site": e["site"], "position": e["position"],
                                       "the_description": said(e["place"]), "the_database": said(want)})
    out["by_kind"] = dict(sorted(out["by_kind"].items()))
    kinds = {"every place agrees": 0, "the same places in another order": 0, "the places of the tile's other site": 0, "neither": 0}
    for s in sites:
        rows = [e for e in entries if e["site"] == s]
        mine = {e["place"] for e in rows}
        t = db.tile(s)
        others = [o for o in (t["sites"] if t else {}) if o != s]
        if all(ffs[s].get(e["position"]) == e["place"] for e in rows):
            kinds["every place agrees"] += 1
        elif mine == {p for pos, p in ffs[s].items() if pos in {e["position"] for e in rows}}:
            kinds["the same places in another order"] += 1
        elif any(mine <= set(db.flip_flops(o).values()) for o in others):
            kinds["the places of the tile's other site"] += 1
        else:
            kinds["neither"] += 1
    out["sites_compared"] = {"sites": len(sites), **kinds}
    out["entries_that_would_agree_under_another_reading_of_the_database"] = {
        name: sum(1 for e in entries if e["position"] in ffs[e["site"]] and move(*ffs[e["site"]][e["position"]]) == e["place"])
        for name, move in READINGS.items()}
    return out


# ---------------------------------------------------------------- comparison 3: the sense as loaded

def grade_sense(entries: list[dict], db: Database) -> dict:
    """As loaded, configuration memory holds the bitstream's bits; a line of an initial value named ZINI is set where
    the value is zero, so a place that reads the opposite of its initial value as loaded agrees with it."""
    out: dict = {"entries": len(entries), "compared": 0, "agree": 0, "differ": 0, "not_compared": 0, "by_kind": {}, "differences": []}
    names: dict[str, int] = {}
    for e in entries:
        t = db.tile(e["site"])
        line = db.initial(t["type"], db.key(e["site"])).get(e["position"]) if t else None
        if line is None:
            out["not_compared"] += 1
            continue
        names[line[2].rsplit(".", 1)[1]] = names.get(line[2].rsplit(".", 1)[1], 0) + 1
        good = e["as_loaded"] == 1 - e["initial_value"]
        out["compared"] += 1
        out["agree" if good else "differ"] += 1
        k = out["by_kind"].setdefault(f"{e['kind_of_site']}, {e['primitive']}", {"entries": 0, "agree": 0})
        k["entries"] += 1
        k["agree"] += good
        if not good and len(out["differences"]) < SHOWN:
            out["differences"].append({"probe": e["probe"], "site": e["site"], "position": e["position"],
                                       "initial_value": e["initial_value"], "as_loaded": e["as_loaded"]})
    out["by_kind"] = dict(sorted(out["by_kind"].items()))
    out["the_lines_named"] = names
    out["listed_not_graded"] = {"what": "the sense in which a place read after a capture: readback, which the database does not describe",
                                "inverted": sum(e["inverted"] for e in entries), "not_inverted": sum(not e["inverted"] for e in entries)}
    return out


# ---------------------------------------------------------------- comparisons 4 and 5: the rule, and the sites not measured

def tally(pairs: list[tuple[str, object, object]]) -> dict:
    bad = [{"site": s, "the_rule": r, "the_database": d} for s, r, d in pairs if r != d]
    return {"sites": len(pairs), "agree": len(pairs) - len(bad), "differ": len(bad), "differences": bad[:SHOWN]}


def grade_rule(rule: dict, db: Database, census: dict, s2_5_rule: dict) -> dict:
    lay = s2_2_shares.layout(census)
    cols = s2_2_shares.columns(lay)
    col_at = {far: c for c in cols for far in c}
    sites = db.sites_of()
    kind_of = {s: db.tile(s)["sites"][s] for s in sites}
    measured = {s["name"] for s in rule.get("sites", [])}
    out: dict = {"sites_of_these_kinds_in_the_database": {k: sum(1 for s in sites if kind_of[s] == k) for k in KINDS},
                 "measured": len(measured), "measured_sites_the_database_does_not_have": sorted(measured - set(sites), key=xy),
                 "obeyed_as_the_rule_says_of_itself": rule.get("obeyed_by_every_site_measured", {})}

    # ---- the slice: the eight positions against the lines of each type of tile, for each of its sites of that kind
    frame_of = rule.get("the_column", {}).get("frame_of_its_column", {})
    width_of = rule.get("the_column", {}).get("frames_of_the_column", {})
    slice_ = {k: {p["position"]: (frame_of.get(k, 0) + p["frame_above_the_lowest"], 32 * p["word_of_the_site_s"] + p["bit"])
                  for p in v} for k, v in rule.get("the_slice", {}).get("positions", {}).items()}
    groups: dict[tuple[str, str], list[str]] = {}
    for s in sites:
        groups.setdefault((db.tile(s)["type"], db.key(s)), []).append(s)
    fits: dict[str, dict] = {}
    for (ttype, key), members in sorted(groups.items()):
        kind = kind_of[members[0]]
        lines = db.initial(ttype, key)
        mine = slice_.get(kind, {})
        agree = sorted(p for p in mine if p in lines and lines[p][:2] == mine[p])
        fits[f"{ttype}.{key}"] = {
            "kind_of_site": kind, "sites": len(members), "measured_here": sum(1 for s in members if s in measured),
            "lines_of_an_initial_value": len(lines), "positions_that_agree": len(agree), "positions": len(mine),
            "the_database": {p: [f, b // 32, b % 32] for p, (f, b, _) in sorted(lines.items())},
            "where_it_differs": {p: {"the_rule": [mine[p][0], mine[p][1] // 32, mine[p][1] % 32],
                                     "the_database": [lines[p][0], lines[p][1] // 32, lines[p][1] % 32] if p in lines else None}
                                 for p in sorted(mine) if p not in agree}}
    out["the_slice"] = fits
    slice_ok = {g: f["positions_that_agree"] == f["positions"] == 8 for g, f in fits.items()}

    # ---- what the rule says of a site by its row and its column
    spans = {tuple(int(n) for n in re.fullmatch(r"(\d+) to (\d+)", k).groups()): v for k, v in rule.get("the_half", {}).get("rows", {}).items()}
    rows_a_half = min((hi - lo + 1 for lo, hi in spans), default=0)
    after = rule.get("the_word", {}).get("the_one_word_more_after_row", {})
    column_of = {int(x): int(v) for x, v in rule.get("the_column", {}).get("measured", {}).items()}

    def half_by_rule(y: int) -> str | None:
        v = next((v for (lo, hi), v in spans.items() if lo <= y <= hi), [])
        return v[0] if len(v) == 1 else None

    def words_by_rule(kind: str, y: int) -> list[int] | None:
        a = after.get(kind, [])
        if len(a) != 1 or not rows_a_half:
            return None
        r = y % rows_a_half
        first = 2 * r + (1 if r > a[0] else 0)
        return [first, first + 1]

    def frame_by_rule(kind: str, x: int, y: int) -> int | None:
        c, h = column_of.get(x), half_by_rule(y)
        if c is None or h is None or kind not in frame_of:
            return None
        its = [col for col in cols if lay["column"][col[0]][:2] == (0, h) and lay["column"][col[0]][3] == c]
        return its[0][frame_of[kind]] if len(its) == 1 and len(its[0]) > frame_of[kind] else None

    halves, words, frames, columns = [], [], [], []
    part_ok: dict[str, dict[str, bool]] = {}
    by_x: dict[int, dict] = {}
    for s in sites:
        x, y = xy(s)
        kind = kind_of[s]
        t = db.tile(s)
        b = t.get("bits", {}).get(BUS)
        ok = part_ok.setdefault(s, {"the_slice": slice_ok[f"{t['type']}.{db.key(s)}"]})
        ffs = db.flip_flops(s)
        theirs_frames = sorted({p[0] for p in ffs.values()})
        far = theirs_frames[0] if len(theirs_frames) == 1 else None
        where = grade_s2.among(lay, cols, far) if far is not None else None
        its_half = lay["column"][far][1] if far in lay["column"] else None
        if half_by_rule(y) is not None:
            halves.append((s, half_by_rule(y), its_half))
            ok["the_half"] = half_by_rule(y) == its_half
        if words_by_rule(kind, y) is not None:
            theirs = list(range(b["offset"], b["offset"] + b["words"])) if b else None
            words.append((s, words_by_rule(kind, y), theirs))
            ok["the_word"] = words_by_rule(kind, y) == theirs
        if kind in frame_of:
            theirs = [col_at[far].index(far), len(col_at[far])] if far in col_at else None
            frames.append((s, [frame_of[kind], width_of.get(kind)], theirs))
            ok["the_frame_of_its_column"] = [frame_of[kind], width_of.get(kind)] == theirs
        col = by_x.setdefault(x, {"sites": 0, "kinds": set(), "measured_here": x in column_of, "the_database": set()})
        col["sites"] += 1
        col["kinds"].add(kind)
        if where is not None:
            col["the_database"].add(where[0])
        if x in column_of:
            columns.append((s, column_of[x], where[0] if where else None))
            ok["the_column"] = where is not None and column_of[x] == where[0]
    out["the_half"] = tally(halves)
    out["the_word"] = tally(words)
    out["the_frame_of_its_column"] = tally(frames)
    out["the_column"] = {"where_the_rule_names_a_column": tally(columns),
                         "columns_of_sites": {str(x): {"sites": c["sites"], "kinds_of_site": sorted(c["kinds"]), "measured": c["measured_here"],
                                                       "the_rule": column_of.get(x), "the_database": sorted(c["the_database"])}
                                              for x, c in sorted(by_x.items())}}

    # ---- beside the LUT RAM: at the sites S2.5 and S3.4 both measured
    both = [s for s in s2_5_rule.get("measured_at", []) if s in measured]
    said_frames = rule.get("beside_the_lut_ram", {}).get("frames_from_the_lowest_of_the_lut_ram", [])
    rows = []
    for s in both:
        t = db.tile(s)
        luts = [db.where(s, f, b) for (_, _), (f, b, _) in db.layout(t["type"], db.key(s)).items()] if t else []
        ffs = list(db.flip_flops(s).values())
        if not luts or not ffs:
            rows.append((s, [said_frames, True], None))
            continue
        gap = sorted({p[0] - min(q[0] for q in luts) for p in ffs})
        same_words = {p[1] for p in ffs} <= {q[1] for q in luts}
        rows.append((s, [said_frames, True], [gap, same_words]))
    out["beside_the_lut_ram"] = {"what": "frames from the lowest of the LUT RAM's four, and whether the words are the LUT RAM's", **tally(rows)}

    # ---- comparison 5: every site of these kinds that was not measured
    rest = [s for s in sites if s not in measured]
    with_column = [s for s in rest if xy(s)[0] in column_of]
    without = [s for s in rest if xy(s)[0] not in column_of]
    per_group: dict[str, dict] = {}
    examples: list[dict] = []
    no_place = 0
    for s in with_column:
        x, y = xy(s)
        kind = kind_of[s]
        far, two = frame_by_rule(kind, x, y), words_by_rule(kind, y)
        if far is None or two is None or kind not in slice_:
            no_place += 1
            continue
        ffs = db.flip_flops(s)
        g = per_group.setdefault(f"{db.tile(s)['type']}.{db.key(s)}", {"sites": 0, "flip_flops": 0, "agree": 0, "sites_at_which_every_one_agrees": 0})
        good = 0
        for pos, (_, bit) in sorted(slice_[kind].items()):
            mine = (far, two[bit // 32], bit % 32)
            want = ffs.get(pos)
            good += mine == want
            if mine != want and len(examples) < SHOWN:
                examples.append({"site": s, "position": pos, "the_rule": said(mine), "the_database": said(want)})
        g["sites"] += 1
        g["flip_flops"] += len(slice_[kind])
        g["agree"] += good
        g["sites_at_which_every_one_agrees"] += good == len(slice_[kind]) == len(ffs)
    needs_no_column = ("the_slice", "the_half", "the_word", "the_frame_of_its_column")
    by_group_without: dict[str, dict] = {}
    for s in without:
        g = by_group_without.setdefault(f"{db.tile(s)['type']}.{db.key(s)}", {"sites": 0, **{k: 0 for k in needs_no_column}})
        g["sites"] += 1
        for k in needs_no_column:
            g[k] += bool(part_ok[s].get(k))
    flip_flops = sum(g["flip_flops"] for g in per_group.values())
    agree = sum(g["agree"] for g in per_group.values())
    out["sites_not_measured"] = {
        "sites": len(rest),
        "in_a_column_of_sites_that_was_measured": {
            "sites": len(with_column), "sites_at_which_the_rule_gives_no_place": no_place, "flip_flops_compared": flip_flops,
            "agree": agree, "differ": flip_flops - agree, "by_type_of_tile_and_site": dict(sorted(per_group.items())), "differences": examples},
        "in_a_column_of_sites_not_measured": {
            "sites": len(without), "what": "the rule names no column of frames for them; held are the parts that do not need it: " + ", ".join(needs_no_column),
            "sites_at_which_each_of_those_agrees": sum(1 for s in without if all(part_ok[s].get(k) for k in needs_no_column)),
            "by_type_of_tile_and_site": dict(sorted(by_group_without.items()))}}
    return out


# ---------------------------------------------------------------- the whole

def sentences(g: dict) -> tuple[list[str], list[str], list[str]]:
    agrees: list[str] = []
    differs: list[str] = []

    def put(ok: bool, text: str) -> None:
        (agrees if ok else differs).append(text)

    for name, key in (("S3.4", "s3_4"), ("S3.3", "s3_3")):
        r = g[key]
        put(r["differ"] == 0 and r["entries"] > 0,
            f"{name}, the flip-flops: {r['agree']} of {r['entries']} at {r['sites']} site(s) lie where the database puts that position's initial value"
            + ("" if r["differ"] == 0 else f"; {r['differ']} do not"))
    r = g["sense"]
    put(r["differ"] == 0 and r["not_compared"] == 0 and r["compared"] > 0,
        f"the sense as loaded: {r['agree']} of {r['compared']} places read the opposite of their initial value, as lines named "
        f"{sorted(r['the_lines_named'])} are set where it is zero" + (f"; {r['not_compared']} have no such line" if r["not_compared"] else ""))
    r = g["rule"]
    if r["measured_sites_the_database_does_not_have"]:
        differs.append(f"the rule: the database has no site of these kinds named {r['measured_sites_the_database_does_not_have']}")
    for group, fit in r["the_slice"].items():
        put(fit["positions_that_agree"] == fit["positions"] == 8,
            f"the rule, the slice of {fit['kind_of_site']}: {fit['positions_that_agree']} of {fit['positions']} positions hold in the lines of {group} "
            f"({fit['sites']} sites, {fit['measured_here']} measured)")
    for part in ("the_half", "the_word", "the_frame_of_its_column"):
        t = r[part]
        if t["sites"]:
            put(t["differ"] == 0, f"the rule, {part.replace('_', ' ')}: {t['agree']} of {t['sites']} sites of these kinds in the database")
    t = r["the_column"]["where_the_rule_names_a_column"]
    if t["sites"]:
        put(t["differ"] == 0, f"the rule, the column as measured: {t['agree']} of {t['sites']} sites in the columns of sites that were measured")
    t = r["beside_the_lut_ram"]
    if t["sites"]:
        put(t["differ"] == 0, f"beside the LUT RAM: at {t['agree']} of {t['sites']} sites the database's lines put the flip-flops in the LUT RAM's words, "
                              f"the frame before its lowest")
    n = r["sites_not_measured"]["in_a_column_of_sites_that_was_measured"]
    if n["sites"]:
        put(n["differ"] == 0 and n["sites_at_which_the_rule_gives_no_place"] == 0,
            f"sites not measured, in a measured column of sites: by the rule {n['agree']} of {n['flip_flops_compared']} flip-flops at {n['sites']} sites "
            f"lie where the database puts them")
    n = r["sites_not_measured"]["in_a_column_of_sites_not_measured"]
    if n["sites"]:
        put(n["sites_at_which_each_of_those_agrees"] == n["sites"],
            f"sites not measured, in a column of sites not measured: at {n['sites_at_which_each_of_those_agrees']} of {n['sites']} every part of the rule "
            f"that needs no column holds")
    not_compared = [
        "the sense in which a place reads after a capture: readback, which the database does not describe; listed beside the sense as loaded",
        "COR0, capture itself, CTL0, restless bits, bit 5 of the status: what the device does, not what the bitstream holds",
        "the candidates of S3.2 and of S3.4's part 1, and part 0's prediction: steps on the way, held in full by the descriptions graded",
        "the 140 changed bits of part 1, the 100 of the frames ...1b9c and ...1b9d among them: S3 says nothing of what they are",
        "the kinds of flip-flop and latches: where the bits lie that make one kind or another S3 did not look for",
    ]
    return agrees, differs, not_compared


def grade(db: Database, s3_3: dict, s3a: dict, s3_4: dict, s3b: dict, rule: dict, s2_5_rule: dict, census: dict) -> dict:
    three, odd3 = entries_of(s3_3, s3a, s3_3.get("site", {}).get("name"))
    four, odd4 = entries_of(s3_4, s3b)
    g: dict = {"what": "the descriptions of S3 held against prjxray-db after the fact (docs/s3_plan.md, section 53); nothing here is part of a description",
               "database_files": db.files, "words_of_the_database_s_lines_not_read": len(db.not_read),
               "names_that_do_not_fit_the_build": odd3 + odd4,
               "s3_4": grade_ffs(four, db), "s3_3": grade_ffs(three, db), "sense": grade_sense(four + three, db),
               "rule": grade_rule(rule, db, census, s2_5_rule)}
    g["agrees"], g["differs"], g["not_compared"] = sentences(g)
    if odd3 or odd4:
        g["differs"].append(f"a map names a site or a position otherwise than its build's record at {len(odd3) + len(odd4)} place(s)")
    return g


def main(argv: list[str]) -> int:
    db = Database.read(Path(argv[1]) if len(argv) > 1 else DEFAULT_DB)
    load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
    result = grade(db, load(S3_3), load(S3A), load(S3_4), load(S3B), load(RULE), load(S2_5_RULE), load(CENSUS))
    print(json.dumps(result, indent=1))
    return 0 if not result["differs"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
