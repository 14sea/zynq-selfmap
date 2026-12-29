#!/usr/bin/env python3
"""The count of S6: of the bits of the configuration memory, which this project can name, which a rule of its own
names, and which it cannot name. A count, and no grade (docs/s6_plan.md, section 6).

    located_s6.py         prints the count as JSON

`host/located.py` and what it printed on 2026-12-21 stay as they are: that figure is a record. This program takes from
it the lists of the descriptions and of the rules, and its reading of a description. The way of counting was fixed by
the owner on 2026-12-29, before this program was written (docs/s6_plan.md, sections 6 and 14):

1. **over** the bits of the frames of block types 0 and 1 the census has, and over each block type apart;
2. **located by measurement**, each bit once: the descriptions of the count of 2026-12-21, and after them the cells of
   block RAM — the table of `bram_a` first, the table of `bram_b` after it;
3. **said by a rule, and not measured**: parted by the stored grades into what the database bears out and what it does
   not. The grade files are read for what they counted. No database is read;
4. **the check bits** apart: of both block types;
5. **apart, and located nowhere**: bits of which this project found what the device does with them, and not what they
   are — the bit a write to block RAM needs, the other bits between two memories where each was asked, and the bits
   that changed at a capture and follow no probe;
6. **a second table, over the kinds in scope**: the count of sites in it is the database's, out of the stored grades,
   and so that table is no closed-book figure.

**Every part is a set of places**, a place being a frame, a word and a bit. A rule's places are made from the rule
file and the census at every site of the columns of sites the rule names, and three things are held before any is
counted: at the sites the rule's own descriptions measured, the reading here gives back places they measured and no
other; the stored grade of the rule compared as many places at as many sites as the rule gives at the other sites;
and a place that another description measured is counted as measured, and not as said by the rule. The count of
2026-12-21 counted by sites: a site of a rule's column that none of the rule's own descriptions has was not measured.
Where another description has such a site, its bits stood in both parts; the figure counted that way is printed
beside the one counted by places. `one_place_in_two_parts` lists every pair of the parts here that share a place.

**Refused, with exit status 1 and no count:** a description, a rule or a list that names a bit outside the frames
counted over; a table of block RAM that is not the file its description names, or that counts the bits that read one
otherwise than it lists them; a map of the check word that does not show its check bits; a rule that does not say one
thing where one is needed, or whose reading does not give back what was measured; a stored grade that is of another
set of places than the rule gives, or that does not say which of its places agree where some of them are measured; a
product of the write side that was not made with the places the search found; a kind of which more have a place than
the database has; a place that the descriptions of two kinds have.

It reads no database and no bitstream, and it changes nothing.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramp_states  # noqa: E402  (the place of a memory in a frame, as the write side of block RAM took it)
import located  # noqa: E402  (the count of 2026-12-21: its descriptions, its rules, its reading of a description)

EVIDENCE = located.EVIDENCE
FRAME_WORDS, WORD_BITS, BLOCKS = located.FRAME_WORDS, located.WORD_BITS, located.BLOCKS
NO_PLACE = 0xFFFFFFFF                                 # in a table of block RAM: a cell without a place

# The tables of block RAM, in the order in which a bit is counted, after the descriptions of host/located.py.
TABLES = (
    ("cells of block RAM, the design bram_a (BRAM.2, confirmed by BRAM.3)", EVIDENCE / "bram_2_17A6" / "table.json"),
    ("cells of block RAM, the design bram_b (BRAM.7, confirmed by BRAM.8)", EVIDENCE / "bram_7_17A6" / "table.json"),
)
# The stored grade of each rule of host/located.py, in its order: the file; where it has the count of the sites of the
# kind that the database has; where it has what it compared at the sites that were not measured, in a column of sites
# the rule names; and the names it gives there to the sites, the places compared, those that agree and those that differ.
GRADES = (
    (EVIDENCE / "s2_grade_2026-11-26" / "grade.json", ("rule", "sites_of_this_kind_in_the_database"),
     ("rule", "sites_not_measured", "in_a_column_of_sites_that_was_measured"), ("sites", "cells_compared", "cells_agree", "cells_differ")),
    (EVIDENCE / "s3_grade_2026-12-04" / "grade.json", ("rule", "sites_of_these_kinds_in_the_database"),
     ("rule", "sites_not_measured", "in_a_column_of_sites_that_was_measured"), ("sites", "flip_flops_compared", "agree", "differ")),
    (EVIDENCE / "s5_rule_grade_2026-12-28" / "grade.json", ("sites", "of_this_kind_in_the_database"),
     ("in_a_column_the_rule_names",), ("sites", "cells", "agree", "differ")),
)
BRAM_GRADE = (EVIDENCE / "bram_grade_2026-12-25" / "grade.json", ("lines", "lines_of_content"))
# The kinds in scope: what, the descriptions that measured it (counted through host/located.py's and then TABLES), and
# its rule (None: no rule gives a place of this kind).
KINDS = (
    ("cells of LUTs at SLICEM sites", (0, 1, 2), 0),
    ("cells of LUTs at SLICEL sites", (5,), 2),
    ("flip-flops", (3, 4), 1),
    ("cells of block RAM", (6, 7), None),
)
SEARCH = EVIDENCE / "bram_18_17A6" / "places.json"    # the search made again: which bit between two memories a write needs
WRITES = (
    ("cells written there and back (BRAM.17)", EVIDENCE / "bram_17_17A6" / "cells.json"),
    ("the sample of every memory (BRAM.14)", EVIDENCE / "bram_14_17A6" / "write_table.json"),
)
# The searches for the flip-flops, each with its bits that changed and followed no probe. The plan names the later one.
NO_PROBE = (
    ("the search under the design s3a (S3.2)", EVIDENCE / "s3_2_17A6_2026-11-30" / "candidates.json"),
    ("the search under the design s3b (S3.4, part 1)", EVIDENCE / "s3_4_part1_17A6" / "candidates.json"),
)
CHECK_WORD = EVIDENCE / "check_word_2026-12-17" / "check_word.json"


def named(path: Path) -> str:
    return str(path.relative_to(ROOT))


def per_million(n: int, of: int) -> int | None:
    return round(1e6 * n / of) if of else None


def at(doc: dict, path: tuple[str, ...]):
    for k in path:
        doc = doc[k]
    return doc


# ---------------------------------------------------------------------------------------------- places
def key(far: int, word: int, bit: int) -> int:
    """A place as one number: the frame address, then the bit of the frame (32 x word + bit)."""
    return far << 12 | word << 5 | bit


def keys_of(frames: dict[int, int], places, what: str) -> list[int]:
    """The places of something stored, each held to the frames counted over."""
    out = []
    for far, word, bit in places:
        if far not in frames or not 0 <= word < FRAME_WORDS or not 0 <= bit < WORD_BITS:
            raise ValueError(f"{what} names {far:#010x}/{word}/{bit}: no bit of a frame of block type {' or '.join(map(str, BLOCKS))} that the census has")
        out.append(key(far, word, bit))
    return out


def cells_of(doc: dict, raw: bytes) -> list[tuple[int, int, int]]:
    """The places of a stored table of block RAM, one for each cell that has one. The table's `what` says how it is
    packed: four bytes a cell, least significant first; bit 0 the sense, bits 1 to 12 the bit of the frame, and from
    bit 13 up which of `frames`."""
    said = doc["table"]
    if len(raw) != said["bytes"] or len(raw) != 4 * doc["cells"] or hashlib.sha256(raw).hexdigest() != said["sha256"]:
        raise ValueError("a table of block RAM is not the file its description names, or not four bytes a cell")
    stored = [x for x, in struct.iter_unpack("<I", raw)]
    frames = [int(f, 16) for f in doc["frames"]]
    if any(x != NO_PLACE and x >> 13 >= len(frames) for x in stored):
        raise ValueError("a table of block RAM names a frame that is not among those listed with it")
    return [(frames[x >> 13], x >> 6 & 127, x >> 1 & 31) for x in stored if x != NO_PLACE]


def read_one(doc: dict) -> list[tuple[int, int, int]]:
    """The places a table of block RAM says are no cell and read one whatever the memories held."""
    said = doc["what_else_the_frames_hold"]
    frames = [int(f, 16) for f in doc["frames"]]
    out = []
    for name, n in said["in_how_many_frames_by_place"].items():
        m = re.fullmatch(r"word (\d+), bit (\d+)", name)
        if not m or n != len(frames):
            raise ValueError(f"a table of block RAM does not say in which of its frames {name!r} reads one")
        out += [(far, int(m.group(1)), int(m.group(2))) for far in frames]
    if len(out) != said["bits_that_are_no_candidates_and_read_one_throughout"]:
        raise ValueError("a table of block RAM counts the bits that read one otherwise than it lists them")
    return out


def check_bits(doc: dict) -> list[int]:
    """The bits of a frame that are its check bits, as the stored map of the check word shows them: the places that add
    no word to the check and are not listed as places without one."""
    without = set(doc["places_without_one"])
    out = [p for p, column in enumerate(doc["columns"]) if column is None and f"{p >> 5}/{p & 31}" not in without]
    if len(out) != doc["bits"] or any(p >> 5 != doc["word"] for p in out):
        raise ValueError("the stored map of the check word does not show its check bits as so many bits of its one word")
    return out


# ---------------------------------------------------------------------------------------------- the rules
def need(v, what: str):
    """The one thing a part of a rule says. Where it says none, or more than one, it gives no place."""
    if isinstance(v, list):
        if len(v) != 1:
            raise ValueError(f"a rule does not say one thing of {what}: {v!r}")
        return v[0]
    return v


def columns(census: dict) -> dict[tuple[str, int], list[int]]:
    """The frames of each column of block type 0, by its half and the number the census gives it. A number that two
    rows of one half have is left out: no rule says which row."""
    rows: dict[tuple[str, int], dict[int, list[int]]] = {}
    for e in census["entries"]:
        if e["block_type"] == 0:
            rows.setdefault((e["half"], e["column"]), {}).setdefault(e["row"], []).append(int(e["far"], 16))
    return {k: next(iter(v.values())) for k, v in rows.items() if len(v) == 1}


def at_every_site(the_column: dict, the_half: dict, cols: dict, site) -> dict[str, list[tuple[int, int, int]]]:
    """The places a rule gives at every site of the columns of sites it names. `site(x, r, frames)` is the rule's own
    part: the places of the site in column x of sites, at row r of its half, whose column has the frames `frames`."""
    out = {}
    for x, column in the_column.items():
        for span, half in the_half.items():
            lo, hi = (int(n) for n in re.fullmatch(r"(\d+) to (\d+)", span).groups())
            frames = cols.get((need(half, f"the half of the rows {span}"), int(need(column, f"the column of sites {x}"))))
            if frames is None:
                raise ValueError(f"the census has no one column of frames where a rule puts the column of sites {x}, rows {span}")
            for y in range(lo, hi + 1):
                try:
                    out[f"SLICE_X{x}Y{y}"] = site(int(x), y - lo, frames)
                except IndexError:
                    raise ValueError(f"a rule puts SLICE_X{x}Y{y} in a frame its column has not") from None
    return out


def words_after(r: int, after: int) -> int:
    """The first word of row r of its half: 2 r, and one more above the row after which one word lies between."""
    return 2 * r + (r > after)


def lut_ram_rule(rule: dict, cols: dict) -> dict[str, list[tuple[int, int, int]]]:
    """The rule of S2.5 (schema s2_5_rule). Which four frames of its column a site has no part of the rule says: the
    sites it lists, each with its frames, show it."""
    moves = [(m["frame_above_the_lowest"], m["bit_of_the_half_word"]) for m in rule["the_six_moves"]["moves"]]
    positions = [(p["word_of_the_site_s_two"], int(p["half"].split()[-1])) for p in rule["the_position"]["positions"].values()]
    after = need(rule["the_word"]["the_one_word_more_after_row"], "the row after which one word lies between")
    place = {far: n for frames in cols.values() for n, far in enumerate(frames)}
    first = need(sorted({place.get(int(s["frames"][0], 16)) for s in rule["sites"]}, key=str), "the first of a site's four frames within its column")
    if first is None:
        raise ValueError("a site the rule lists lies in no column of frames of the census")
    return at_every_site(rule["the_column"]["measured"], rule["the_half"]["rows"], cols,
                         lambda x, r, frames: [(frames[first + f], words_after(r, after) + w, low + b) for w, low in positions for f, b in moves])


def flip_flop_rule(rule: dict, cols: dict) -> dict[str, list[tuple[int, int, int]]]:
    """The rule of S3.4 (schema s3_4_rule). The kind of site of a column of sites is the rule's own word of the columns
    it was measured in."""
    kind_of = {x: kind for kind, m in rule["measured"].items() for x in m["columns_of_sites"]}

    def site(x: int, r: int, frames: list[int]) -> list[tuple[int, int, int]]:
        if x not in kind_of:
            raise ValueError(f"the rule does not say of which kind the sites of column {x} are")
        kind = kind_of[x]
        first = rule["the_column"]["frame_of_its_column"][kind]
        w = words_after(r, need(rule["the_word"]["the_one_word_more_after_row"][kind], "the row after which one word lies between"))
        return [(frames[first + p["frame_above_the_lowest"]], w + p["word_of_the_site_s"], p["bit"]) for p in rule["the_slice"]["positions"][kind]]
    return at_every_site(rule["the_column"]["measured"], rule["the_half"]["rows"], cols, site)


def lut_rule(doc: dict, cols: dict) -> dict[str, list[tuple[int, int, int]]]:
    """The rule of S5.2 (schema s5_rule)."""
    rule = doc["rule"]
    positions = [need(p, "the position of a LUT") for p in rule["the_position"].values()]

    def site(x: int, r: int, frames: list[int]) -> list[tuple[int, int, int]]:
        first = need(rule["the_frames_by_the_place_in_the_pair"]["odd" if x % 2 else "even"], "the first frame of a site")
        w = need(rule["the_word"].get(str(r), []), f"the word of row {r} of a half")
        return [(frames[first + f], w + dw, low + b) for dw, low in positions for f, b in rule["the_moves"]]
    return at_every_site(rule["the_column"], rule["the_half"], cols, site)


READINGS = (lut_ram_rule, flip_flop_rule, lut_rule)   # of the rules of host/located.py, in its order


# ---------------------------------------------------------------------------------------------- the parts
def measured(rows: list[tuple[str, str, str, list[int]]]) -> tuple[list[dict], set[int], list[set[int]]]:
    """Each place once, in the order of the rows (what, the file, the label, the places): what is said of each row, all
    the places, and the places of each row."""
    seen: set[int] = set()
    by, each = [], []
    for what, file, label, keys in rows:
        own = set(keys)
        new = own - seen
        seen |= new
        each.append(own)
        by.append({"what": what, "file": file, "label": label, "places": len(keys), "counted_here": len(new), "already_counted_or_twice_in_it": len(keys) - len(new)})
    return by, seen, each


def said(n: int, sites: dict[str, list[int]], own_sites: set[str], own: set[int], every: set[int], each: list[set[int]], whats: list[str], grade: dict, grade_file: str) -> tuple[dict, set[int]]:
    """What rule n gives and no description measured, parted by its stored grade: what is said of it, and those places."""
    what, file, _, _ = located.RULES[n]
    inside = own_sites & set(sites)
    back = {k for s in inside for k in sites[s]}
    if not back <= own:
        raise ValueError(f"the reading of the rule of {what} does not give back what was measured: {len(back - own)} place(s) it gives at the sites its own descriptions measured are none of theirs")
    rest_sites = [s for s in sites if s not in own_sites]
    rest = {k for s in rest_sites for k in sites[s]}
    also = rest & every
    _, _, part, names = GRADES[n]
    g = dict(zip(("sites", "compared", "agree", "differ"), (at(grade, part)[k] for k in names)))
    if (g["sites"], g["compared"]) != (len(rest_sites), len(rest)):
        raise ValueError(f"the stored grade of the rule of {what} compared {g['compared']} place(s) at {g['sites']} site(s); the rule gives {len(rest)} at the {len(rest_sites)} "
                         "site(s) of its columns that its own descriptions did not measure: the grade is of another set")
    if also and g["agree"] != g["compared"]:
        raise ValueError(f"the stored grade of the rule of {what} does not say which of its places agree, and {len(also)} of them are measured by another description")
    none = rest - every
    return {"what": what, "file": named(file), "sites_in_its_columns": len(sites), "places_it_gives": len({k for v in sites.values() for k in v}),
            "sites_its_own_descriptions_measured": len(inside), "places_at_them": len(back),
            "sites_they_did_not_measure": len(rest_sites), "places_at_those": len(rest),
            "of_those_measured_by_another_description": {
                "places": len(also), "by_description": {whats[k]: len(rest & each[k]) for k in range(len(each)) if rest & each[k]},
                "at_the_sites": [s for s in rest_sites if every.intersection(sites[s])]},
            "places_said_and_not_measured": len(none),
            "the_stored_grade": dict(g, file=grade_file),
            "borne_out_by_the_database": g["agree"] - len(also), "differing_from_the_database": g["differ"],
            "not_held_to_the_database": g["compared"] - g["agree"] - g["differ"]}, none


def write_side(tables: list[tuple[str, str, list[int]]], search: dict, search_file: str, writes: list[tuple[str, str, dict]], place_of, frames: dict[int, int]) -> tuple[dict, dict, set[int], set[int]]:
    """The bit a write to block RAM needs, and the other bits between two memories where each was asked: what is said of
    each, the places that read one in every reading, and the other bits. `place_of(half, frame)` is the place of a
    memory in a frame as the write side took it."""
    ones, reads_one, _ = measured([(what, file, "", keys) for what, file, keys in tables])
    found = {side: s["place"] for side, s in search["sides"].items()}
    frame_of = {r["dir"]: int(r["written"][0]["address"], 16) for r in search["runs"]}
    asked = set(keys_of(frames, [(frame_of[e["run"]], e["word"], e["bit"]) for e in search["entries"] if e["what"] == "asked"], "the search"))
    kept = [e for e in search["entries"] if e.get("kept")]
    rows = [("the search made again (BRAM.18)", search_file, len(kept), sorted(set(keys_of(frames, [(frame_of[e["run"]], e["word"], e["bit"]) for e in kept], "the search"))))]
    for what, file, doc in writes:
        if doc["each_write_with_the_place_of_its_memory"] != found:
            raise ValueError(f"{what}: its writes were not made with the places the search found")
        kept = [e for e in doc["entries"] if any(b["before"] != b["after"] for b in e["bit"])]
        rows.append((what, file, sum(1 for e in kept for b in e["bit"] if b["before"] != b["after"]),
                     sorted(set(keys_of(frames, [place_of(e["half"], int(e["address"].split("/")[0], 16)) for e in kept], what)))))
    by, sent, _ = measured([(what, file, "", keys) for what, file, _, keys in rows])
    need_ = {"what": "the bit between two memories that a write to block RAM needs: sent other than it reads, a cell of the memory keeps the write. "
                     "What the bit is, is not known; it is counted as located nowhere",
             "places_that_are_no_cell_and_read_one_in_every_reading": {
                 "places": len(reads_one), "by_table": [{k: v for k, v in r.items() if k != "label"} for r in ones]},
             "sent_other_than_it_reads_in_a_write_that_was_kept": {
                 "places": len(sent), "of_them_among_those_that_read_one": len(sent & reads_one),
                 "by_product": [dict({k: v for k, v in r.items() if k != "label"}, writes_that_were_kept=n) for r, (_, _, n, _) in zip(by, rows)]}}
    others = asked - sent
    other = {"what": "the other bits between two memories, at the one pair where each was asked in a write of its own: no cell kept its write with one of them. "
                     "What they are, is not known",
             "file": search_file, "bits_asked": len(asked), "places": len(others)}
    return need_, other, reads_one, others


def no_probe(searches: list[tuple[str, str, dict]], frames: dict[int, int]) -> tuple[dict, set[int], set[int]]:
    """The bits that changed at a capture and followed no probe: what is said of them, those that read the same at
    every capture, and those that read otherwise between two captures of one state."""
    lists = ("changed_and_the_same_at_every_capture", "restless")
    parts = [measured([(what, file, "", keys_of(frames, [(int(e["far"], 16), e["word"], e["bit"]) for e in doc[name]], what)) for what, file, doc in searches]) for name in lists]
    return {"what": "bits of block type 0 that read otherwise after a capture than as loaded and followed no probe. What they are, is not known",
            "changed_and_the_same_at_every_capture": {"places": len(parts[0][1]), "by_search": [{k: v for k, v in r.items() if k != "label"} for r in parts[0][0]]},
            "other_between_two_captures_of_one_state": {"places": len(parts[1][1]), "by_search": [{k: v for k, v in r.items() if k != "label"} for r in parts[1][0]]}}, parts[0][1], parts[1][1]


def by_block(keys: set[int], frames: dict[int, int], sizes: dict[int, int]) -> dict:
    out = {}
    for t in BLOCKS:
        n = sum(1 for k in keys if frames[k >> 12] == t)
        out[str(t)] = {"bits": n, "of_a_million": per_million(n, sizes[t])}
    return out


# ---------------------------------------------------------------------------------------------- the count
def count(stored: dict) -> dict:
    """The count, from what is stored (`read_stored` says what that is)."""
    census = stored["census"]
    frames = {int(e["far"], 16): e["block_type"] for e in census["entries"] if e["block_type"] in BLOCKS}
    sizes = {t: sum(1 for b in frames.values() if b == t) * FRAME_WORDS * WORD_BITS for t in BLOCKS}
    total = sum(sizes.values())

    # ---- 2: located by measurement
    rows = [(what, named(path), doc.get("label"), keys_of(frames, located.places_of(doc, how), what)) for (what, path, how), doc in zip(located.MEASURED, stored["docs"])]
    rows += [(what, named(path), doc.get("label"), keys_of(frames, cells_of(doc, raw), what)) for (what, path), (doc, raw) in zip(TABLES, stored["tables"])]
    by, every, each = measured(rows)
    whats = [r[0] for r in rows]

    # ---- 3: said by a rule, and not measured
    cols = columns(census)
    rules, nones = [], []
    for n, ((what, _, _, measured_in), rule, grade) in enumerate(zip(located.RULES, stored["rules"], stored["grades"])):
        sites = {s: keys_of(frames, places, f"the rule of {what}") for s, places in READINGS[n](rule, cols).items()}
        own_sites = set().union(*(located.sites_of(stored["docs"][k]) for k in measured_in))
        r, none = said(n, sites, own_sites, set().union(*(each[k] for k in measured_in)), every, each, whats, grade, named(GRADES[n][0]))
        rules.append(r)
        nones.append(none)
    by_rule = set().union(*nones)

    # ---- 4: the check bits
    check = check_bits(stored["check_word"])
    checks = {far << 12 | p for far in frames for p in check}

    # ---- 5: apart, and located nowhere
    tables = [(what, named(path), keys_of(frames, read_one(doc), what)) for (what, path), (doc, _) in zip(TABLES, stored["tables"])]
    writes = [(what, named(path), doc) for (what, path), doc in zip(WRITES, stored["writes"])]
    needs, other, reads_one, others = write_side(tables, stored["search"], named(SEARCH), writes, stored["place_of"], frames)
    follow, changed, restless = no_probe([(what, named(path), doc) for (what, path), doc in zip(NO_PROBE, stored["no_probe"])], frames)

    parts = {"located by measurement": every, "said by a rule and not measured": by_rule, "the check bits": checks,
             "no cell of block RAM, and reads one in every reading": reads_one, "the other bits between two memories": others,
             "changed at a capture and the same at every capture": changed, "other between two captures of one state": restless}
    names = list(parts)
    shared = [{"parts": [a, b], "places": len(parts[a] & parts[b])} for i, a in enumerate(names) for b in names[i + 1:] if parts[a] & parts[b]]
    in_a_part = set().union(*parts.values())

    # ---- 6: the kinds in scope
    kinds = []
    for what, descriptions, n in KINDS:
        row = {"what": what}
        if n is None:
            cells, given, borne = at(stored["bram_grade"], BRAM_GRADE[1]), 0, 0
        else:
            sites = at(stored["grades"][n], GRADES[n][1])
            row["sites_in_the_part_as_the_database_has_them"] = sum(sites.values()) if isinstance(sites, dict) else sites
            cells = row["sites_in_the_part_as_the_database_has_them"] * located.RULES[n][2]
            given, borne = rules[n]["places_said_and_not_measured"], rules[n]["borne_out_by_the_database"]
        have = len(set().union(*(each[k] for k in descriptions)))
        if cells < have + given:
            raise ValueError(f"more {what} have a place than the database has: the stored grade is of another part")
        kinds.append(dict(row, in_the_part_as_the_database_has_it=cells, located_by_measurement=have, said_by_a_rule_and_borne_out_by_the_database=borne,
                          said_by_a_rule_and_not_borne_out=given - borne, with_no_place=cells - have - given))
    if sum(r["located_by_measurement"] for r in kinds) != len(every):
        raise ValueError("a place lies in the descriptions of two kinds, or in those of none")

    return {
        "schema": "located_s6", "schema_version": 1,
        "what": "what part of the bits of the configuration memory this project has located: a count, and no grade (docs/s6_plan.md, section 6). "
                "Every part is a set of places — a frame, a word and a bit — and `one_place_in_two_parts` lists the parts that share one",
        "over": {"block_types": list(BLOCKS), "frames": len(frames), "words_a_frame": FRAME_WORDS, "bits": total,
                 "by_block_type": {str(t): {"frames": sizes[t] // (FRAME_WORDS * WORD_BITS), "bits": sizes[t]} for t in BLOCKS}},
        "located_by_measurement": {"bits": len(every), "of_a_million": per_million(len(every), total), "by_block_type": by_block(every, frames, sizes), "by_description": by},
        "said_by_a_rule_and_not_measured": {
            "places": len(by_rule), "of_a_million": per_million(len(by_rule), total),
            "borne_out_by_the_database": sum(r["borne_out_by_the_database"] for r in rules),
            "differing_from_the_database": sum(r["differing_from_the_database"] for r in rules),
            "not_held_to_the_database": sum(r["not_held_to_the_database"] for r in rules),
            "counted_by_sites_as_on_2026_12_21": sum(r["places_at_those"] for r in rules),
            "of_those_measured_by_another_description": sum(r["of_those_measured_by_another_description"]["places"] for r in rules),
            "by_rule": rules},
        "the_check_bits": {"bits": len(checks), "bits_a_frame": len(check), "word": stored["check_word"]["word"], "file": named(CHECK_WORD),
                           "by_block_type": {str(t): {"bits": sizes[t] // (FRAME_WORDS * WORD_BITS) * len(check)} for t in BLOCKS}},
        "apart_and_located_nowhere": {"the_bit_a_write_to_block_ram_needs": needs, "the_other_bits_between_two_memories": other, "bits_that_changed_and_follow_no_probe": follow},
        "one_place_in_two_parts": {"pairs_of_parts_held": len(names) * (len(names) - 1) // 2, "pairs_that_share_a_place": shared},
        "in_no_part": {"what": "the bits of which nothing above is said", "bits": total - len(in_a_part), "of_a_million": per_million(total - len(in_a_part), total),
                       "by_block_type": {str(t): {"bits": sizes[t] - sum(1 for k in in_a_part if frames[k >> 12] == t)} for t in BLOCKS}},
        "by_kind": {"what": "of each kind in scope: how many the part has, how many are located by measurement, how many a rule gives that the database bears out, and "
                            "how many have no place. The count of what the part has is the database's, out of the stored grades: this table is no closed-book figure",
                    "kinds": kinds}}


def read_stored() -> dict:
    """Everything the count is made of, as it is stored."""
    def j(path: Path) -> dict:
        return json.loads(path.read_text())
    search = j(SEARCH)
    design = j(bramp_states.DESIGN)
    table = bramp_states.stored_table(design)
    found = bramp_states.places_from(search)

    @lru_cache(maxsize=None)                          # a memory has one place in a frame, whichever of its cells is asked
    def place_of(half: int, far: int) -> tuple[int, int, int]:
        p = bramp_states.place_of(design, table, half, far, found)
        return p["address"], p["word"], p["bit"]
    tables = [j(path) for _, path in TABLES]
    return {"census": j(located.CENSUS), "docs": [j(path) for _, path, _ in located.MEASURED], "rules": [j(path) for _, path, _, _ in located.RULES],
            "grades": [j(g[0]) for g in GRADES], "bram_grade": j(BRAM_GRADE[0]),
            "tables": [(doc, (path.parent / doc["table"]["file"]).read_bytes()) for (_, path), doc in zip(TABLES, tables)],
            "search": search, "writes": [j(path) for _, path in WRITES], "place_of": place_of,
            "no_probe": [j(path) for _, path in NO_PROBE], "check_word": j(CHECK_WORD)}


def main(argv: list[str]) -> int:
    try:
        print(json.dumps(count(read_stored()), indent=1))
    except (OSError, ValueError) as e:
        print(f"no count: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
