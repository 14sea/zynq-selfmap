"""The index of the description (description/index.json; docs/s6_plan.md, section 7), held to the files it names.

The index says where the description is, how much is in each file, what each was held to and with what result. It has no
result of its own. So every hash, every number and every section it names is looked up here in the files; and no file of
a kind that it names may stand in the tree without being in it."""
from __future__ import annotations

import hashlib
import json
import re
import struct
import unittest
from functools import lru_cache
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "description" / "index.json"
GUIDE = ROOT / "description" / "README.md"
WAYS = ("a confirming step", "a write", "the grade", "the second die", "another source")
NO_PLACE = 0xFFFFFFFF


@lru_cache(maxsize=None)
def index() -> dict:
    return json.loads(INDEX.read_text())


@lru_cache(maxsize=None)
def read(path: str):
    return json.loads((ROOT / path).read_text())


def value(v):
    return len(v) if isinstance(v, (list, dict)) else v


def at(d, path: str):
    """What stands at a path of keys: a value; the length of a list or an object; `*` adds up over a list."""
    head, _, rest = path.partition("/")
    if head == "*":
        return sum(at(x, rest) if rest else value(x) for x in d)
    d = d[int(head)] if isinstance(d, list) else d[head]
    return at(d, rest) if rest else value(d)


def not_so(path: str, says: dict) -> list:
    """The keys of `says` at which that file has something else, with both."""
    d, out = read(path), []
    for k, said in says.items():
        there = at(d, k)
        if (type(there), there) != (type(said), said):
            out.append((path, k, said, there))
    return out


class TheIndex(unittest.TestCase):
    def test_every_file_is_there_and_is_the_one_that_was_hashed(self) -> None:
        named = [(e["path"], e["sha256"]) for e in index()["files"]] + [(e["with_it"]["path"], e["with_it"]["sha256"]) for e in index()["files"] if "with_it" in e]
        self.assertEqual([p for p, h in named if hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h], [])
        self.assertEqual((len(named), len({p for p, _ in named})), (26, 26))

    def test_the_label_is_the_one_in_the_file(self) -> None:
        self.assertEqual([(e["path"], e["label"], read(e["path"])["label"]) for e in index()["files"] if read(e["path"])["label"] != e["label"]], [])

    def test_every_number_of_entries_is_the_files(self) -> None:
        self.assertEqual([x for e in index()["files"] for x in not_so(e["path"], e["counted"])], [])
        self.assertEqual([e["path"] for e in index()["files"] if e["entries"] not in e["counted"].values()], [])

    def test_what_each_was_held_to_says_what_the_index_says_it_does(self) -> None:
        wrong, asked = [], 0
        for e in index()["files"]:
            for h in e["held_since"]:
                asked += len(h["says"])
                if isinstance(h["says"], list):
                    text = " ".join((ROOT / h["file"]).read_text().split())
                    wrong += [(h["file"], words) for words in h["says"] if words not in text]
                else:
                    wrong += not_so(h["file"], h["says"])
                wrong += [(h["file"], k) for k in h.get("the_same_here", []) if read(h["file"])[k] != read(e["path"])[k]]
        self.assertEqual(wrong, [])
        self.assertGreater(asked, 90)

    def test_a_table_kept_as_bytes_has_a_place_of_its_own_for_every_cell(self) -> None:
        for e in index()["files"]:
            if "with_it" in e:
                b = (ROOT / e["with_it"]["path"]).read_bytes()
                places = struct.unpack(f"<{len(b) // 4}I", b)
                with self.subTest(e["path"]):
                    self.assertEqual((len(places), len(set(places)), NO_PLACE in places), (e["entries"], e["entries"], False))
                    self.assertEqual(read(e["path"])["table"], {"file": Path(e["with_it"]["path"]).name, "bytes": len(b), "sha256": e["with_it"]["sha256"]})

    def test_where_there_is_a_schema_the_file_keeps_to_it(self) -> None:
        for e in index()["files"]:
            if e["schema_file"]:
                with self.subTest(e["path"]):
                    jsonschema.Draft202012Validator(json.loads((ROOT / e["schema_file"]).read_text())).validate(read(e["path"]))
        used = {e["schema_file"] for e in index()["files"]} - {None}
        # The one that no file keeps to is the copied one, which has no place for most of what was found (proposal.md, section 4).
        self.assertEqual({f"schemas/{p.name}" for p in (ROOT / "schemas").glob("*.schema.json")} - used, {"schemas/self_map_v2.schema.json"})

    def test_the_sections_it_names_are_there(self) -> None:
        for e in index()["files"]:
            doc, number = re.fullmatch(r"(docs/\w+\.md), section (\d+)", e["made_by"]["told_in"]).groups()
            with self.subTest(e["path"]):
                self.assertEqual(len(re.findall(rf"^## {number}\. ", (ROOT / doc).read_text(), re.M)), 1)

    def test_it_says_of_each_whether_the_grade_and_the_second_die_held_it(self) -> None:
        for e in index()["files"]:
            ways = {h["by"] for h in e["held_since"]}
            with self.subTest(e["path"]):
                self.assertLessEqual(ways, set(WAYS))
                for way in ("the grade", "the second die"):
                    self.assertTrue(way in ways or any(n.startswith(way) for n in e["not_held_by"]), way)

    def test_no_file_of_these_kinds_is_left_out(self) -> None:
        kinds = {read(e["path"])["schema"] for e in index()["files"]}
        named = {e["path"] for e in index()["files"]} | {h["file"] for e in index()["files"] for h in e["held_since"]}
        there = set()
        for p in [*(ROOT / "census").rglob("*.json"), *(ROOT / "evidence").rglob("*.json")]:
            m = re.search(rb'"schema": "(\w+)"', p.read_bytes()[:4096])
            if m and m[1].decode() in kinds:
                there.add(str(p.relative_to(ROOT)))
        self.assertEqual(sorted(there - named), [])
        self.assertGreater(len(there), 24)


class TheGuide(unittest.TestCase):
    def test_its_table_has_the_files_and_the_numbers_of_the_index(self) -> None:
        rows = [tuple(c.strip().strip("`") for c in line.strip("|").split("|")) for line in GUIDE.read_text().splitlines() if re.match(r"\| .*\.json` \|", line)]
        self.assertEqual([(r[1], r[2]) for r in rows], [(e["path"], f"{e['entries']:,}") for e in index()["files"]])


if __name__ == "__main__":
    unittest.main()
