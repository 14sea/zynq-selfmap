#!/usr/bin/env python3
"""After the fact: hold the descriptions of block RAM against prjxray-db (docs/bram_plan.md, sections 34 and 35).

Not part of any judge and of no chain: it was written after every run of the stage was stored, judged and committed,
and after section 34 had said what it compares and section 35 what the owner decided. It reads the descriptions as
they are stored and changes none of them. A disagreement is a finding, not a failure of the stage: the database is one
more witness, not the answer.

    grade_bram.py [--form] [<the database's directory of the family>]

Graded: the cells of the 120 memories of 18 Kb of the design bram_b (BRAM.7), the sense in which a cell reads, the
cells of the 60 memories of 36 Kb of bram_a (BRAM.2) through this project's own rule of halves (BRAM.8), the
database's lines of content the other way round — the designs fill every block RAM of the device, so no line should
be left without a cell — and which two halves a site of 36 Kb is. Listed and no grade: what lines the database has at
the places of a frame that read one whatever the memories hold (sections 21 and 28), and the other lines of the files
its lines of content stand in.

With `--form` nothing is graded: the names of the files it would read and the names of their lines with every number
struck out, and how many lines have each such name — no frame and no bit (section 34, "The form of the files").

How the database's numbers are read is S2's grading's (`host/grade_s2.py`): a tile has a first frame address and a
first word; a line gives a frame of the tile and a bit counted from the tile's first word, 32 to a word, bit 0 the
least significant. Other readings are counted and named; none is taken as agreement. What is new here, and was
expected when this was written, not known: a tile names two halves and has an entry for block type 1, which is taken
by the block type of its first frame address (UG470) and not by its name; the content of a half stands as lines named
for the half as the first or the second of its tile and for the primitive's values `INIT_yy` and `INITP_yy` with the
number of a bit.

The number of a cell is tied to the database's by the relation the design's own generator lays the loaded content
with (`pl/bram_b/bram_b_regs.v`, after UG473): bit 16 j + i of `INIT_yy` is bit i of word 16 yy + j, and bit 2 j + i
of `INITP_yy` is bit 16 + i of word 128 yy + j. BRAM.8 held that relation on the device.

It parses no bitstream and reads no report of Vivado; the names of sites are the builds' records.
"""
from __future__ import annotations

import array
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import grade_s2  # noqa: E402  (S2's grading: the database's tiles and lines, and how their numbers are read)
from grade_s2 import DEFAULT_DB, DEVICE, FRAME_WORDS, READINGS, SHOWN, said  # noqa: E402

EVIDENCE = ROOT / "evidence"
TABLE_B = EVIDENCE / "bram_7_17A6" / "table.json"
TABLE_A = EVIDENCE / "bram_2_17A6" / "table.json"
HALVES = EVIDENCE / "bram_8_17A6" / "confirmed.json"
CANDIDATES = EVIDENCE / "bram_6_17A6" / "candidates.json"
DESIGN_B = ROOT / "pl" / "bram_b" / "design.json"
BUILD_B = ROOT / "pl" / "bram_b" / "build.json"
DESIGN_A = ROOT / "pl" / "bram_a" / "design.json"
BUILD_A = ROOT / "pl" / "bram_a" / "build.json"
BLOCK_TYPE = 1                                       # UG470: bits 25 to 23 of a frame address; the content of block RAM
HALF = "RAMB18"                                      # the builds' name for a memory of 18 Kb: RAMB18_XxYy
WORDS, WIDTH, DATA = 1024, 18, 16                    # a half as bram_b has it: words of 16 data bits and 2 of parity
VALUE = 256                                          # bits of one INIT or INITP value (UG473)
LINE = re.compile(HALF + r"_Y(\d+)\.(INITP?)_([0-9A-F]{2})\[(\d+)\]")   # a line of content, as section 34 expects it
NO_PLACE = 0xFFFFFFFF
FRAME_BITS = 32 * FRAME_WORDS

EXCHANGES = {                                        # orders in which a half's places would be the database's; each is named
    "the address counted from the other end": lambda a, b: (WORDS - 1 - a, b),
    "the bits of a word counted from the other end": lambda a, b: (a, WIDTH - 1 - b),
    "the two parity bits of a word counted before its data bits": lambda a, b: (a, (b + DATA) % WIDTH),
}


def xy(name: str) -> tuple[int, int]:
    m = re.fullmatch(r"[A-Z0-9]+_X(\d+)Y(\d+)", name)
    if not m:
        raise ValueError(f"not the name of a site: {name!r}")
    return int(m.group(1)), int(m.group(2))


def is_half(name: str) -> bool:
    return re.fullmatch(HALF + r"_X\d+Y\d+", name) is not None


def cell_of(value: str, yy: int, n: int) -> tuple[int, int] | None:
    """The address and the bit of port A's word that bit n of INIT_yy or INITP_yy is; None beyond a value or a memory."""
    width, first = (DATA, 0) if value == "INIT" else (WIDTH - DATA, DATA)
    if n >= VALUE or yy >= WORDS * width // VALUE:
        return None
    return (VALUE // width) * yy + n // width, first + n % width


def struck(name: str) -> str:
    """A name with every number struck out: the two digits of a value's name, and every run of digits."""
    return re.sub(r"\d+", "#", re.sub(r"(?<=_)[0-9A-F]{2}(?=\[)", "##", name))


def opened(root: Path, device: str = DEVICE) -> tuple[dict, dict[str, dict[str, str]], dict[str, str]]:
    """The grid, and for each type of tile that holds a half the text of every `segbits` file of that type."""
    grid = root / device / "tilegrid.json"
    tiles = json.loads(grid.read_text())
    kinds = sorted({t["type"] for t in tiles.values() if any(is_half(s) for s in t.get("sites", {}))})
    files = {k: sorted(p for p in root.glob(f"segbits_{k.lower()}.*db") if p.name.endswith(".db")) for k in kinds}
    read = {str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest() for f in [grid, *(p for fs in files.values() for p in fs)]}
    return tiles, {k: {p.name: p.read_text() for p in fs} for k, fs in files.items()}, read


class Database(grade_s2.Database):
    """S2's reading of the database, over the tiles that hold halves. `texts`: for a type of tile, each of its files."""

    def __init__(self, tiles: dict, texts: dict[str, dict[str, str]]) -> None:
        super().__init__(tiles, {name: text for files in texts.values() for name, text in files.items()})
        self.files_of = {kind: sorted(files) for kind, files in texts.items()}
        self.laid: dict[str, tuple[dict, dict, dict]] = {}

    @classmethod
    def read(cls, root: Path, device: str = DEVICE) -> "Database":
        tiles, texts, read = opened(root, device)
        db = cls(tiles, texts)
        db.files = read
        return db

    def halves_of(self, tile: dict) -> list[str]:
        """The halves a tile names, the first of the tile first: by Y."""
        return sorted((s for s in tile.get("sites", {}) if is_half(s)), key=lambda s: xy(s)[1])

    def entry(self, tile: dict) -> dict | None:
        """The tile's entry for block type 1, by the block type of its first frame address; None unless it has one."""
        found = [b for b in tile.get("bits", {}).values() if int(b["baseaddr"], 16) >> 23 & 7 == BLOCK_TYPE]
        return found[0] if len(found) == 1 else None

    def at(self, tile: dict, frame: int, bit: int) -> tuple[int, int, int] | None:
        b = self.entry(tile)
        return None if b is None else (int(b["baseaddr"], 16) + frame, b["offset"] + bit // 32, bit % 32)

    def layout(self, kind: str) -> tuple[dict, dict, dict]:
        """For a type of tile: which half of the tile -> (address, bit) -> (frame of the tile, bit of the tile, marked);
        what was passed by of the lines of content; and how many lines of each file were used."""
        if kind not in self.laid:
            out: dict[int, dict] = {}
            passed = {"lines_of_content_with_more_or_fewer_than_one_bit": 0, "lines_of_content_numbered_beyond_a_memory": 0, "cells_that_two_lines_put_at_two_places": 0}
            used = {}
            for name in self.files_of.get(kind, []):
                n = 0
                for feature, bits in self.lines[name]:
                    m = LINE.fullmatch(feature)
                    if not m:
                        continue
                    cell = cell_of(m.group(2), int(m.group(3), 16), int(m.group(4)))
                    half = out.setdefault(int(m.group(1)), {})
                    if len(bits) != 1:
                        passed["lines_of_content_with_more_or_fewer_than_one_bit"] += 1
                    elif cell is None:
                        passed["lines_of_content_numbered_beyond_a_memory"] += 1
                    elif half.get(cell, bits[0]) != bits[0]:
                        passed["cells_that_two_lines_put_at_two_places"] += 1
                    else:
                        half[cell] = bits[0]
                        n += 1
                used[name] = n
            self.laid[kind] = (out, passed, used)
        return self.laid[kind]

    def of_half(self, half: str) -> dict[tuple[int, int], tuple[int, int, bool]]:
        t = self.tile(half)
        if t is None or self.entry(t) is None:
            return {}
        return self.layout(t["type"])[0].get(self.halves_of(t).index(half), {})

    def content(self, half: str) -> dict[tuple[int, int], tuple[int, int, int]]:
        """(address, bit) -> frame address, word, bit; empty where the database has no such half or no lines for it."""
        t = self.tile(half)
        return {c: self.at(t, f, b) for c, (f, b, _) in self.of_half(half).items()}

    def key(self, half: str) -> str:
        t = self.tile(half)
        return "no such site in the database" if t is None else f"{t['type']}.{HALF}_Y{self.halves_of(t).index(half)}"


# ---------------------------------------------------------------- the descriptions

def reader(table: dict, raw: bytes):
    """The table's places as its `what` says they are stored: cell number -> place, and -> whether it reads inverted."""
    cells = array.array("I")
    cells.frombytes(raw[:len(raw) - len(raw) % 4])
    if sys.byteorder != "little":
        cells.byteswap()
    frames = [int(f, 16) for f in table["frames"]]

    def place(n: int) -> tuple[int, int, int] | None:
        v = cells[n] if n < len(cells) else NO_PLACE
        if v == NO_PLACE or v >> 13 >= len(frames):
            return None
        return frames[v >> 13], (v >> 1 & 0xFFF) // 32, (v >> 1 & 0xFFF) % 32

    def inverted(n: int) -> bool:
        return n < len(cells) and cells[n] != NO_PLACE and bool(cells[n] & 1)
    return place, inverted


def memories_of(table: dict, design: dict, build: dict, listed: str) -> tuple[list[str], list[str]]:
    """The memories of a table in its order, each by the site the build's record has its cell at. Where the table's
    name is not the build's, that is listed."""
    names, odd = [], []
    for i, (named, m) in enumerate(zip(table[listed], design["ram"][listed])):
        placed = build["memory_primitives"].get(m["cell"])
        if placed is None:
            odd.append(f"memory {i}: the build has no record of its cell")
            names.append(named)
            continue
        if named != placed["site"]:
            odd.append(f"memory {i}: the table names {named}, the build placed it at {placed['site']}")
        names.append(placed["site"])
    if len(table[listed]) != len(design["ram"][listed]):
        odd.append(f"the table lists {len(table[listed])} memories and the design's record {len(design['ram'][listed])}")
    return names, sorted(odd)


# ---------------------------------------------------------------- comparison 1: the cells of the halves

def grade_cells(table: dict, raw: bytes, names: list[str], db: Database) -> dict:
    words, width = table["words"], table["width"]
    place, _ = reader(table, raw)
    out: dict = {"entries": len(names) * words * width, "halves": len(names), "agree": 0, "differ": 0,
                 "halves_the_database_does_not_have": [n for n in names if db.tile(n) is None],
                 "cells_the_table_has_no_place_for": 0, "cells_the_database_has_no_line_for": 0, "differences": [],
                 "by_data_and_parity": {"data": {"cells": 0, "agree": 0}, "parity": {"cells": 0, "agree": 0}},
                 "by_column_of_sites": {}, "by_type_of_tile_and_half": {}}
    kinds = {"every place agrees": 0, "the same places in another order": 0, "the places of the tile's other half": 0, "neither": 0}
    orders: dict[str, int] = {}
    other = {name: 0 for name in READINGS}
    for h, name in enumerate(names):
        theirs = db.content(name)
        mine = [place((h * words + a) * width + b) for a in range(words) for b in range(width)]
        good = 0
        groups = [out[k].setdefault(key, {"cells": 0, "agree": 0}) for k, key in (("by_column_of_sites", str(xy(name)[0])), ("by_type_of_tile_and_half", db.key(name)))]
        for n, p in enumerate(mine):
            a, b = divmod(n, width)
            w = theirs.get((a, b))
            part = out["by_data_and_parity"]["data" if b < DATA else "parity"]
            part["cells"] += 1
            out["cells_the_table_has_no_place_for"] += p is None
            out["cells_the_database_has_no_line_for"] += w is None
            if p is not None and p == w:
                good += 1
                part["agree"] += 1
            elif len(out["differences"]) < SHOWN:
                out["differences"].append({"half": name, "address": a, "bit": b, "the_description": said(p), "the_database": said(w)})
            if w is not None:
                for reading, move in READINGS.items():
                    other[reading] += move(*w) == p
        out["agree"] += good
        out["differ"] += len(mine) - good
        for g in groups:
            g["cells"] += len(mine)
            g["agree"] += good
        t = db.tile(name)
        if mine and good == len(mine):
            kinds["every place agrees"] += 1
        elif None not in mine and set(mine) == set(theirs.values()):
            kinds["the same places in another order"] += 1
            by = [x for x, move in EXCHANGES.items() if all(theirs.get(move(*divmod(n, width))) == p for n, p in enumerate(mine))]
            orders[by[0] if by else "none of those named"] = orders.get(by[0] if by else "none of those named", 0) + 1
        elif t is not None and None not in mine and any(set(mine) == set(db.content(o).values()) for o in db.halves_of(t) if o != name):
            kinds["the places of the tile's other half"] += 1
        else:
            kinds["neither"] += 1
    out["by_column_of_sites"] = dict(sorted(out["by_column_of_sites"].items(), key=lambda kv: int(kv[0])))
    out["by_type_of_tile_and_half"] = dict(sorted(out["by_type_of_tile_and_half"].items()))
    out["halves_compared"] = {"halves": len(names), **kinds}
    out["orders_in_which_a_half_s_places_would_be_the_database_s"] = dict(sorted(orders.items()))
    out["entries_that_would_agree_under_another_reading_of_the_database"] = other
    return out


# ---------------------------------------------------------------- comparison 2: the sense

def grade_sense(table: dict, raw: bytes, names: list[str], db: Database) -> dict:
    """A cell of the table that is not inverted reads one where it holds one. A line of the database is set where the
    cell holds one, unless it is marked with the database's "!". The two agree where a cell is inverted and its line
    marked, or neither."""
    words, width = table["words"], table["width"]
    _, inverted = reader(table, raw)
    out: dict = {"cells": len(names) * words * width, "compared": 0, "agree": 0, "differ": 0, "not_compared": 0,
                 "cells_the_description_has_inverted": 0, "lines_marked": 0, "differences": []}
    for h, name in enumerate(names):
        lines = db.of_half(name)
        for n in range(words * width):
            a, b = divmod(n, width)
            inv = inverted(h * words * width + n)
            out["cells_the_description_has_inverted"] += inv
            line = lines.get((a, b))
            if line is None:
                out["not_compared"] += 1
                continue
            out["compared"] += 1
            out["lines_marked"] += line[2]
            out["agree" if line[2] == inv else "differ"] += 1
            if line[2] != inv and len(out["differences"]) < SHOWN:
                out["differences"].append({"half": name, "address": a, "bit": b, "the_description_has_it_inverted": inv, "the_database_marks_its_line": line[2]})
    return out


# ---------------------------------------------------------------- comparison 3: the sites of 36 Kb, through the rule of halves

def grade_sites(table: dict, raw: bytes, names: list[str], both: dict, db: Database) -> dict:
    """The table of bram_a held to the database through what BRAM.8 found: which halves a site is, and which bit of
    which half a bit of the site's word is."""
    words, width = table["words"], table["width"]
    place, _ = reader(table, raw)
    pairs = {s["site"]: s["halves"] for s in both["sites"]}
    rule = {e["bit_of_the_site"]: (e["which_half"], e["address_less_the_site_s"], e["bit_of_the_half"]) for e in both["rule"]}
    out: dict = {"what": "the cells of the sites of 36 Kb, each held to the database's place for the cell of a half that the rule of BRAM.8 makes it; "
                         "a check of the grader and of the rule against the cells of the halves, and no second grade",
                 "entries": len(names) * words * width, "sites": len(names), "agree": 0, "differ": 0,
                 "sites_the_rule_names_no_halves_for": [n for n in names if n not in pairs],
                 "bits_of_a_word_the_rule_says_nothing_of": [b for b in range(width) if b not in rule], "differences": []}
    for s, name in enumerate(names):
        halves = [db.content(h) for h in pairs.get(name, [])]
        for n in range(words * width):
            a, b = divmod(n, width)
            p = place(s * words * width + n)
            r = rule.get(b)
            want = halves[r[0]].get((a + r[1], r[2])) if r is not None and r[0] < len(halves) else None
            if p is not None and p == want:
                out["agree"] += 1
            else:
                out["differ"] += 1
                if len(out["differences"]) < SHOWN:
                    out["differences"].append({"site": name, "address": a, "bit": b, "the_description": said(p), "the_database_by_the_rule": said(want)})
    return out


# ---------------------------------------------------------------- comparison 4: the database's lines, the other way round

def grade_lines(table: dict, raw: bytes, names: list[str], db: Database) -> dict:
    """Every line of content the database has for a half of the device: is its place a place of the table?"""
    words, width = table["words"], table["width"]
    place, _ = reader(table, raw)
    index = {int(f, 16): i for i, f in enumerate(table["frames"])}
    mine = bytearray(len(index) * FRAME_BITS)
    for n in range(len(names) * words * width):
        p = place(n)
        if p is not None:
            mine[index[p[0]] * FRAME_BITS + 32 * p[1] + p[2]] = 1
    out: dict = {"halves_the_database_has": 0, "halves_the_database_has_and_the_table_has_not": [], "lines_of_content": 0,
                 "at_a_place_of_the_table": 0, "at_no_place_of_the_table": 0, "the_first_of_those": [],
                 "at_a_place_another_line_has": 0, "places_of_the_table": sum(mine), "places_of_the_table_no_line_names": 0,
                 "passed_by": {}, "lines_used_by_file": {}}
    seen = bytearray(len(mine))
    elsewhere: set = set()
    beyond = 0
    for tile_name in sorted(db.tiles):
        t = db.tiles[tile_name]
        if t["type"] not in db.files_of:
            continue
        lay = db.layout(t["type"])[0]
        beyond += sum(len(cells) for k, cells in lay.items() if k >= len(db.halves_of(t)))
        for k, half in enumerate(db.halves_of(t)):
            out["halves_the_database_has"] += 1
            if half not in names:
                out["halves_the_database_has_and_the_table_has_not"].append(half)
            for (a, b), (f, bit, _) in lay.get(k, {}).items():
                p = db.at(t, f, bit)
                out["lines_of_content"] += 1
                at = index[p[0]] * FRAME_BITS + 32 * p[1] + p[2] if p is not None and p[0] in index and 32 * p[1] + p[2] < FRAME_BITS else None
                if at is not None and mine[at]:
                    out["at_a_place_of_the_table"] += 1
                    out["at_a_place_another_line_has"] += seen[at]
                    seen[at] = 1
                else:
                    out["at_no_place_of_the_table"] += 1
                    out["at_a_place_another_line_has"] += p in elsewhere
                    elsewhere.add(p)
                    if len(out["the_first_of_those"]) < SHOWN:
                        out["the_first_of_those"].append({"half": half, "address": a, "bit": b, "the_database": said(p)})
    out["places_of_the_table_no_line_names"] = out["places_of_the_table"] - sum(seen)
    for kind in sorted(db.files_of):
        _, passed, used = db.layout(kind)
        for what, n in passed.items():
            out["passed_by"][what] = out["passed_by"].get(what, 0) + n
        out["lines_used_by_file"].update(used)
    out["passed_by"]["lines_of_content_for_a_half_the_tile_has_not"] = beyond
    return out


# ---------------------------------------------------------------- comparison 5: the pairs

def grade_pairs(both: dict, db: Database) -> dict:
    """That a site of 36 Kb is the two halves BRAM.8 found it to be, the first of them the first of the tile."""
    out: dict = {"pairs": len(both["sites"]), "agree": 0, "differ": 0, "differences": []}
    for s in both["sites"]:
        t = db.tile(s["site"])
        theirs = db.halves_of(t) if t is not None else None
        if theirs is not None and theirs == list(s["halves"]):
            out["agree"] += 1
        else:
            out["differ"] += 1
            if len(out["differences"]) < SHOWN:
                out["differences"].append({"site": s["site"], "the_description": list(s["halves"]), "the_database": theirs if theirs is not None else "no such site"})
    return out


# ---------------------------------------------------------------- no grade: what else the database has there

def what_else(candidates: dict, db: Database) -> dict:
    """The database's word, and no grade: the lines it has at the places of a frame that read one whatever the
    memories held, and the names of the other lines of the files its lines of content stand in. A line of a file with
    no content may be of block type 0; its bits are read here as if of block type 1, and a place it shares so is said
    with the file's name."""
    frames = {int(f, 16) for f in candidates["frames_with_candidates"]}
    ones = {tuple(int(x) for x in re.fullmatch(r"word (\d+), bit (\d+)", k).groups()) for k in candidates["what_else_the_frames_hold"]["in_how_many_frames_by_place"]}
    out: dict = {"what": "what the database has beside the content, as its word and no grade (docs/bram_plan.md, section 35, point 4)",
                 "places_that_read_one_whatever_the_memories_held": len(frames) * len(ones), "of_them_at_a_bit_of_a_line_of_the_database": 0,
                 "the_lines_at_such_places": {}, "by_file": {}}
    hit: set = set()
    for kind in sorted(db.files_of):
        tiles = [t for t in db.tiles.values() if t["type"] == kind and db.entry(t) is not None]
        used = db.layout(kind)[2]
        for name in db.files_of[kind]:
            rest = [(feature, bits) for feature, bits in db.lines[name] if not LINE.fullmatch(feature)]
            entry = out["by_file"].setdefault(name, {"lines_of_content_used": used.get(name, 0), "other_lines": len(rest)})
            if used.get(name, 0):
                names: dict[str, int] = {}
                for feature, _ in rest:
                    names[struck(feature)] = names.get(struck(feature), 0) + 1
                entry["names_of_the_other_lines_numbers_struck_out"] = dict(sorted(names.items()))
            for feature, bits in rest:
                for t in tiles:
                    for f, bit, _ in bits:
                        p = db.at(t, f, bit)
                        if p[0] in frames and (p[1], p[2]) in ones:
                            hit.add(p)
                            where = out["the_lines_at_such_places"].setdefault(name, {})
                            where[feature] = where.get(feature, 0) + 1
    out["of_them_at_a_bit_of_a_line_of_the_database"] = len(hit)
    return out


# ---------------------------------------------------------------- the form of the files, and nothing of their numbers

def form(tiles: dict, texts: dict[str, dict[str, str]]) -> dict:
    """What section 34 lets be seen before the grading: names with every number struck out, and counts."""
    db = Database(tiles, texts)
    out: dict = {"what": "the form of the database's files for block RAM: names with every number struck out and how many lines have each; no frame and no bit "
                         "(docs/bram_plan.md, section 34)", "types_of_tile_that_hold_a_half": {}, "files": {}}
    for kind in sorted(texts):
        its = [t for t in tiles.values() if t["type"] == kind]
        sites: dict[str, int] = {}
        entries: dict[str, int] = {}
        for t in its:
            for s, v in t.get("sites", {}).items():
                sites[f"{struck(s)}: {v}"] = sites.get(f"{struck(s)}: {v}", 0) + 1
            for name, b in t.get("bits", {}).items():
                key = f"{name}: block type {int(b['baseaddr'], 16) >> 23 & 7}; " + ", ".join(sorted(b))
                entries[key] = entries.get(key, 0) + 1
        out["types_of_tile_that_hold_a_half"][kind] = {"tiles": len(its), "tiles_with_one_entry_of_block_type_1": sum(db.entry(t) is not None for t in its),
                                                         "sites": dict(sorted(sites.items())), "entries": dict(sorted(entries.items()))}
        used = db.layout(kind)[2]
        for name in db.files_of[kind]:
            names: dict[str, int] = {}
            for feature, bits in db.lines[name]:
                key = f"{struck(feature)}: {len(bits)} bit(s)" + (", marked" if any(b[2] for b in bits) else "")
                names[key] = names.get(key, 0) + 1
            out["files"][name] = {"lines": len(db.lines[name]), "lines_of_content_as_expected": used[name], "names": dict(sorted(names.items()))}
        out["types_of_tile_that_hold_a_half"][kind]["passed_by"] = db.layout(kind)[1]
    out["words_of_lines_not_read"] = len(db.not_read)
    return out


# ---------------------------------------------------------------- the whole

def sentences(g: dict) -> tuple[list[str], list[str], list[str]]:
    agrees: list[str] = []
    differs: list[str] = []

    def put(ok: bool, text: str) -> None:
        (agrees if ok else differs).append(text)

    r = g["cells"]
    put(r["differ"] == 0 and r["entries"] > 0,
        f"the cells of the halves: {r['agree']} of {r['entries']} of {r['halves']} halves lie where the database puts that cell of that half"
        + ("" if r["differ"] == 0 else f"; {r['differ']} do not"))
    for name, n in r["orders_in_which_a_half_s_places_would_be_the_database_s"].items():
        differs.append(f"the numbering of the cells: {n} half(s) have the database's places in another order" + ("" if name == "none of those named" else f", and would agree with {name}"))
    r = g["sense"]
    put(r["differ"] == 0 and r["not_compared"] == 0 and r["compared"] > 0,
        f"the sense: {r['agree']} of {r['compared']} cells read as the database's lines say, {r['lines_marked']} of the lines marked and "
        f"{r['cells_the_description_has_inverted']} of the cells inverted" + (f"; {r['not_compared']} have no line" if r["not_compared"] else ""))
    r = g["sites"]
    put(r["differ"] == 0 and r["entries"] > 0,
        f"the cells of the sites of 36 Kb, through the rule of halves: {r['agree']} of {r['entries']} of {r['sites']} sites lie where the database puts the cell of the half"
        + ("" if r["differ"] == 0 else f"; {r['differ']} do not"))
    put(r["agree"] == g["cells"]["agree"] and r["entries"] == g["cells"]["entries"],
        f"the two tables count alike: {r['agree']} of {r['entries']} through the rule, {g['cells']['agree']} of {g['cells']['entries']} of the halves")
    r = g["lines"]
    put(r["at_no_place_of_the_table"] == 0 and r["at_a_place_another_line_has"] == 0 and r["places_of_the_table_no_line_names"] == 0 and r["lines_of_content"] > 0
        and not r["halves_the_database_has_and_the_table_has_not"] and not any(r["passed_by"].values()),
        f"the other way round: {r['at_a_place_of_the_table']} of the database's {r['lines_of_content']} lines of content for {r['halves_the_database_has']} halves lie at a place of the table"
        + (f"; {r['at_no_place_of_the_table']} do not" if r["at_no_place_of_the_table"] else "")
        + (f"; {r['at_a_place_another_line_has']} lie where another line does" if r["at_a_place_another_line_has"] else "")
        + (f"; {r['places_of_the_table_no_line_names']} places of the table have no line" if r["places_of_the_table_no_line_names"] else "")
        + (f"; {len(r['halves_the_database_has_and_the_table_has_not'])} halves of the database are not in the table" if r["halves_the_database_has_and_the_table_has_not"] else "")
        + (f"; {sum(r['passed_by'].values())} lines of content were passed by" if any(r["passed_by"].values()) else ""))
    r = g["pairs"]
    put(r["differ"] == 0 and r["pairs"] > 0,
        f"the pairs: {r['agree']} of {r['pairs']} sites of 36 Kb are in the database's grid the two halves the description names, the first of them the first of the tile"
        + ("" if r["differ"] == 0 else f"; {r['differ']} are not"))
    if not g["the_memory"]["as_the_grader_takes_it"]:
        differs.append("the memory: the design's record is not of words of 16 data bits and 2 of parity, 1024 of them, so the numbers of the cells are not tied to the database's")
    not_compared = [
        "the widths of port B and every other setting of a memory: not located by this project",
        "that outputs move when frames are read, and of which memories (sections 28 and 33); the wrong words given to a design in use (sections 21 and 28): what the device does",
        "bit 5 of the status and the map of the check bits: what the device does; the database has no lines for them",
        "that the reads left the cells alone: what the device does",
        "the candidates of BRAM.1 and BRAM.6 and the predictions of 2026-12-22 and 2026-12-23: steps on the way, held to what the device showed",
        "the places that read one whatever the memories held: listed with what the database has there, as its word (`what_else`), and no grade",
    ]
    return agrees, differs, not_compared


def grade(db: Database, b: dict, a: dict, halves: dict, candidates: dict) -> dict:
    """`b` and `a`: of bram_b and of bram_a, each {"table", "raw", "design", "build"}; `halves`: BRAM.8's product;
    `candidates`: BRAM.6's."""
    names_b, odd_b = memories_of(b["table"], b["design"], b["build"], "halves")
    names_a, odd_a = memories_of(a["table"], a["design"], a["build"], "sites")
    both = halves["the_two_designs_on_one_another"]
    ram = b["design"]["ram"]
    g: dict = {"what": "the descriptions of block RAM held against prjxray-db after the fact (docs/bram_plan.md, sections 34 and 35); nothing here is part of a description",
               "database_files": db.files, "words_of_the_database_s_lines_not_read": len(db.not_read),
               "names_that_do_not_fit_the_builds": odd_b + odd_a,
               "the_memory": {"words": ram["words"], "width": ram["width"], "data_bits": ram["data_bits"],
                              "as_the_grader_takes_it": (ram["words"], ram["width"], ram["data_bits"], b["table"]["words"], b["table"]["width"]) == (WORDS, WIDTH, DATA, WORDS, WIDTH)},
               "cells": grade_cells(b["table"], b["raw"], names_b, db), "sense": grade_sense(b["table"], b["raw"], names_b, db),
               "sites": grade_sites(a["table"], a["raw"], names_a, both, db), "lines": grade_lines(b["table"], b["raw"], names_b, db),
               "pairs": grade_pairs(both, db), "what_else": what_else(candidates, db)}
    g["agrees"], g["differs"], g["not_compared"] = sentences(g)
    if g["names_that_do_not_fit_the_builds"]:
        g["differs"].append(f"a table names a memory otherwise than the build's record at {len(g['names_that_do_not_fit_the_builds'])} place(s)")
    return g


def main(argv: list[str]) -> int:
    rest = [x for x in argv[1:] if x != "--form"]
    root = Path(rest[0]) if rest else DEFAULT_DB
    if "--form" in argv[1:]:
        tiles, texts, read = opened(root)
        print(json.dumps({**form(tiles, texts), "database_files": sorted(read)}, indent=1))
        return 0
    db = Database.read(root)
    load = lambda p: json.loads(Path(p).read_text())    # noqa: E731
    one = lambda t, d, bld: {"table": load(t), "raw": (Path(t).parent / load(t)["table"]["file"]).read_bytes(), "design": load(d), "build": load(bld)}    # noqa: E731
    result = grade(db, one(TABLE_B, DESIGN_B, BUILD_B), one(TABLE_A, DESIGN_A, BUILD_A), load(HALVES), load(CANDIDATES))
    print(json.dumps(result, indent=1))
    return 0 if not result["differs"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
