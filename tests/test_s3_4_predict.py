"""S3.4 on the host, part 0: the prediction made before the board was asked — host/s3_4_predict.py; docs/s3_plan.md,
sections 41, 43 and 45.

The prediction puts the table of one slice (S3.3) on the rule the LUT RAM obeys (S2.5). It is made on the host from
stored results and records, is stored with its hash before the design is on a card, and decides nothing: the chains
of parts 1 and 2 hold what they found against it and say hit or miss."""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import re
import subprocess
import sys
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s3_4_chain  # noqa: E402
import s3_4_chain2  # noqa: E402
import s3_4_predict as P  # noqa: E402
import s3_4_states as st  # noqa: E402

STORED = ROOT / "evidence" / "s3_4_prediction_2026-12-02"
DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(P.CENSUS.read_text())
RULE = json.loads(P.RULE.read_text())
FF_MAP = json.loads(P.FF_MAP.read_text())
AT = DESIGN["probes"]["at"]
# The table of S3.3's one slice, as the README beside the prediction prints it: position -> (which of the row's two words, the bit).
TABLE = {"AFF": (0, 3), "BFF": (0, 28), "CFF": (1, 1), "DFF": (1, 26), "A5FF": (0, 6), "B5FF": (0, 22), "C5FF": (1, 9), "D5FF": (1, 19)}
COLUMN = {10: 26, 12: 27, 16: 36, 20: 38, 24: 41, 28: 44, 30: 45, 32: 47, 34: 48, 38: 51, 42: 53}   # column of sites -> column of the census: S2.5 measured these


def xy(name: str) -> tuple[int, int]:
    return tuple(int(v) for v in re.fullmatch(r"SLICE_X(\d+)Y(\d+)", name).groups())


def frame(x: int, y: int) -> int:
    """This file's own reckoning of the frame: the 31st of the 36 of the column of the census, in the half of the row."""
    its = sorted(int(e["far"], 16) for e in CENSUS["entries"] if e["block_type"] == 0 and e["column"] == COLUMN[x] and e["half"] == ("bottom" if y < 50 else "top"))
    assert len(its) == 36
    return its[31]


class ThePrediction(unittest.TestCase):
    def setUp(self) -> None:
        self.doc = json.loads((STORED / "prediction.json").read_text())

    def test_what_is_stored_is_what_the_program_prints_and_what_the_chains_are_given(self) -> None:
        raw = (STORED / "prediction.json").read_bytes()
        readme = (STORED / "README.md").read_text()
        self.assertIn(f"sha256 of `prediction.json`: `{hashlib.sha256(raw).hexdigest()}`", readme)
        self.assertEqual(self.doc, P.predict(), "made again from the stored results it was made from, it is the same")
        p = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s3_4_predict.py")], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr, p.stdout.encode()), (0, "", raw), "and byte for byte what the command prints")
        self.assertEqual((s3_4_chain.PREDICTION, s3_4_chain2.PREDICTION), (STORED / "prediction.json",) * 2)
        self.assertEqual(self.doc["from"], {"the_rule_of_s2_5": "evidence/s2_5b_17A6/rule.json", "the_table_of_s3_3": "evidence/s3_3_17A6_2026-12-01/ff_map.json",
                                            "census": str(P.CENSUS.relative_to(ROOT)), "design": "pl/s3b/design.json"})
        self.assertEqual((self.doc["schema"], self.doc["label"], self.doc["slicem_sites"], self.doc["slicel_sites"], self.doc["places"]),
                         ("s3_4_prediction", "closed-book in its programs", 111, 111, 888))

    def test_the_program_reads_stored_results_and_nothing_of_the_design_s_build(self) -> None:
        tree = ast.parse((ROOT / "host" / "s3_4_predict.py").read_text())
        imported = sorted({x.name for n in ast.walk(tree) if isinstance(n, ast.Import) for x in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)})
        self.assertEqual(imported, ["__future__", "json", "pathlib", "re", "s3_4_states", "sys"], "no serial port, no run script, no judge")
        text = (ROOT / "host" / "s3_4_predict.py").read_text().split('"""', 2)[2]   # the program, without the words at its head
        for word in (".bit", "build.json", "placement", "serial", "ebaz", "subprocess", "open("):
            self.assertNotIn(word, text, word)
        self.assertEqual((P.RULE.relative_to(ROOT).as_posix(), P.FF_MAP.relative_to(ROOT).as_posix()), ("evidence/s2_5b_17A6/rule.json", "evidence/s3_3_17A6_2026-12-01/ff_map.json"))

    def test_the_forms(self) -> None:
        f = self.doc["forms"]
        self.assertEqual(f["the_half"], {"0 to 49": "bottom", "50 to 99": "top"})
        self.assertEqual({int(x): c for x, c in f["the_column"].items()}, COLUMN)
        self.assertEqual((f["the_frame"], f["the_word"]), ({"of_its_column": 31, "frames_of_that_column": 36}, {"words_a_row": 2, "one_word_more_after_row": 24}))
        self.assertEqual({t["position"]: (t["word_of_the_row_s_two"], t["bit"]) for t in f["the_table"]}, TABLE)
        self.assertEqual([t["position"] for t in f["the_table"]], DESIGN["probes"]["positions"])
        self.assertEqual({t["inverted"] for t in f["the_table"]}, {True})
        self.assertEqual(f["read_from"], {"site": "SLICE_X10Y77", "primitive": "FDRE", "frame": "0x00000d1f", "words": [55, 56]})

    def test_every_slicem_probe_has_a_place_and_every_slicel_site_a_column(self) -> None:
        self.assertEqual([s["site"] for s in self.doc["sites"]], list(range(222)))
        places = set()
        for s, a in zip(self.doc["sites"], AT):
            x, y = xy(a["name"])
            self.assertEqual((s["name"], s["kind_of_site"], s["primitive"], s["half"]), (a["name"], a["kind_of_site"], a["primitive"], "bottom" if y < 50 else "top"))
            if a["kind_of_site"] == "SLICEL":
                self.assertEqual(s["census_column"], COLUMN[x - 1], "the column of the SLICEM site of the X before it")
                self.assertEqual(sorted(k for k in s if k not in ("site", "name", "kind_of_site", "primitive", "half", "census_column")), ["frames_of_the_column"],
                                 "of a SLICEL site no frame, no word, no bit and no sense is said")
                continue
            row = y % 50
            first = 2 * row + (1 if row > 24 else 0)
            self.assertEqual((s["census_column"], s["row_of_its_half"], int(s["frame"], 16), s["words"]), (COLUMN[x], row, frame(x, y), [first, first + 1]))
            for k, q in enumerate(s["probes"]):
                position = DESIGN["probes"]["positions"][k]
                self.assertEqual((q["probe"], q["position"], int(q["far"], 16), q["word"], q["bit"]), (8 * a["site"] + k, position, frame(x, y), first + TABLE[position][0], TABLE[position][1]))
                self.assertIs(q["inverted"], True if a["primitive"] == "FDRE" else None, "a sense is said for the sites of FDRE and for no other")
                places.add((q["far"], q["word"], q["bit"]))
        self.assertEqual(len(places), 888, "no two probes at one place")
        self.assertEqual(P.places(self.doc), {(int(q["far"], 16), q["word"], q["bit"]): (q["probe"], q["inverted"]) for s in self.doc["sites"] for q in s.get("probes", [])})
        cols = P.slicel_columns(self.doc)
        self.assertEqual((sum(cols.values()), cols[("bottom", 36)], cols[("top", 36)], cols[("top", 26)]), (888, 400, 400, 8))

    def test_the_thirteen_frames_are_those_the_readme_names(self) -> None:
        readme = (STORED / "README.md").read_text()
        table = readme.split("Under it the 888 places lie in thirteen frames:")[1].split("For the one site")[0]
        named = sorted(set(re.findall(r"`(0x[0-9a-f]{8})`", table)))
        self.assertEqual((named, len(named)), (self.doc["frames_with_places"], 13))
        by_frame: dict[str, list[str]] = {}
        for s in self.doc["sites"]:
            if "frame" in s:
                by_frame.setdefault(s["frame"], []).append(s["name"])
        self.assertEqual((len(by_frame["0x0040121f"]), len(by_frame["0x0000121f"]), by_frame["0x00401a9f"], by_frame["0x00000d1f"]), (50, 50, ["SLICE_X42Y40"], ["SLICE_X10Y77"]))
        for far, names in by_frame.items():
            if len(names) == 1:
                self.assertRegex(table, rf"`{far}`[^\n]*`{names[0]}`")

    def test_for_the_site_already_measured_it_gives_what_was_measured_and_that_is_no_test(self) -> None:
        site = next(s for s in self.doc["sites"] if s["name"] == "SLICE_X10Y77")
        self.assertEqual([(q["far"], q["word"], q["bit"], q["inverted"]) for q in site["probes"]], [(e["far"], e["word"], e["bit"], e["inverted"]) for e in FF_MAP["entries"]])
        self.assertIn("That is no test of it", (STORED / "README.md").read_text())

    def test_forms_that_do_not_give_the_site_measured_its_places_make_no_prediction(self) -> None:
        """The forms are read off S2.5's rule and S3.3's table, so they give SLICE_X10Y77 what S3.3 found; the program
        asks it all the same, of whatever the forms give (the mutants of 59c249a)."""
        real = P.forms
        for name, change in (("a sense that is the other", lambda t: dict(t, inverted=not t["inverted"])), ("another bit", lambda t: dict(t, bit=t["bit"] ^ 1))):
            with self.subTest(name):
                other = lambda *a, change=change: (lambda f: dict(f, the_table=[change(f["the_table"][0])] + f["the_table"][1:]))(real(*a))   # noqa: E731
                with unittest.mock.patch.object(P, "forms", other):
                    with self.assertRaisesRegex(ValueError, "for the one site already measured the forms do not give the places S3.3 found"):
                        P.predict()

    def test_forms_that_do_not_carry_are_refused(self) -> None:
        def changed(doc: dict, path: list, value) -> dict:
            d = copy.deepcopy(doc)
            at = d
            for k in path[:-1]:
                at = at[k]
            at[path[-1]] = value
            return d
        P.forms(RULE, FF_MAP, CENSUS)
        for name, rule, ff_map, says in (
                ("the rule of another step", dict(RULE, schema="s3_4_rule"), FF_MAP, "they are not given as those two documents"),
                ("a table that is no description", RULE, dict(FF_MAP, schema="ram_map"), "they are not given as those two documents"),
                ("a rule of the word that was not obeyed", changed(RULE, ["obeyed_by_every_site_measured", "the_word"], False), FF_MAP, "do not obey one rule of the half and one of the word"),
                ("a row that is not fixed", changed(RULE, ["the_word", "the_one_word_more_after_row"], [24, 25]), FF_MAP, "does not say after which one row the one word more lies"),
                ("a row that is `true`", changed(RULE, ["the_word", "the_one_word_more_after_row"], [True]), FF_MAP, "does not say after which one row the one word more lies"),
                ("halves that are one", changed(RULE, ["the_half", "rows", "0 to 49"], ["top"]), FF_MAP, "does not give each fifty rows one half"),
                ("a column of sites in two columns", changed(RULE, ["the_column", "measured", "16"], [36, 37]), FF_MAP, "did not find the column of sites 16 in one column of the census"),
                ("seven probes", RULE, dict(FF_MAP, entries=FF_MAP["entries"][:7]), "S3.3's table does not have the eight probes of one site"),
                ("places in two frames", RULE, changed(FF_MAP, ["entries", 0, "far"], "0x00000d1e"), "S3.3's places are not in one frame and two words next to each other"),
                ("a site that is none", RULE, changed(FF_MAP, ["site", "name"], "RAMB18_X0Y0"), "is no name of a site"),
                ("a frame outside the column measured", RULE, dict(FF_MAP, entries=[dict(e, far="0x00000d9f") for e in FF_MAP["entries"]]),
                 "S3.3's frame 0x00000d9f is not in the column of the census S2.5 measured for its column of sites"),
                ("words that are not the row's", RULE, dict(FF_MAP, entries=[dict(e, word=e["word"] - 1) for e in FF_MAP["entries"]]),
                 r"S3.3's words \[54, 55\] are not those S2.5's rule gives row 27 of its half"),
                # the review of 59c249a, point 6: what is not made as the two documents are is refused as that, and not by whatever error it runs into
                ("a probe that is `true`", RULE, changed(FF_MAP, ["entries", 1, "probe"], True), "S3.3's table does not have the eight probes of one site"),
                ("an entry that is none", RULE, changed(FF_MAP, ["entries", 3], None), "S3.3's table does not have the eight probes of one site"),
                ("a bit that is `true`", RULE, changed(FF_MAP, ["entries", 2, "bit"], True), "S3.3's table has what is no place for probe 2"),
                ("a bit no word has", RULE, changed(FF_MAP, ["entries", 2, "bit"], 99), "S3.3's table has what is no place for probe 2"),
                ("a word that is `false`", RULE, changed(FF_MAP, ["entries", 5, "word"], False), "S3.3's table has what is no place for probe 5"),
                ("a frame that is a number", RULE, changed(FF_MAP, ["entries", 0, "far"], 0xD1F), "S3.3's table has what is no place for probe 0"),
                ("a sense that is a number", RULE, changed(FF_MAP, ["entries", 7, "inverted"], 1), "S3.3's table has what is no place for probe 7"),
                ("a rule of the word that is a list", dict(RULE, the_word=[24]), FF_MAP, r"they are not made as those two documents are \(AttributeError"),
                ("a rule without its halves", {k: v for k, v in RULE.items() if k != "the_half"}, FF_MAP, r"they are not made as those two documents are \(KeyError"),
                ("columns that are a list", changed(RULE, ["the_column", "measured"], [26, 27]), FF_MAP, r"they are not made as those two documents are \(AttributeError"),
                ("a table without its site", RULE, {k: v for k, v in FF_MAP.items() if k != "site"}, "is no name of a site")):
            with self.subTest(name):
                with self.assertRaisesRegex(ValueError, says):
                    P.forms(rule, ff_map, CENSUS)


class HeldAgainstWhatWasFound(unittest.TestCase):
    """On the device's own census, with findings made up here: the prediction's own places, and for the SLICEL sites
    places in the columns it says."""

    def setUp(self) -> None:
        self.doc = json.loads((STORED / "prediction.json").read_text())
        cols = P.columns(CENSUS)
        self.table: dict[int, dict] = {}
        for s in self.doc["sites"]:
            if "probes" in s:
                for q in s["probes"]:
                    self.table[q["probe"]] = {"far": q["far"], "word": q["word"], "bit": q["bit"], "inverted": True}
            else:
                its, beside = cols[(s["half"], s["census_column"])], self.doc["sites"][s["site"] - 111]
                for k, q in enumerate(beside["probes"]):
                    self.table[8 * s["site"] + k] = {"far": f"{its[5]:#010x}", "word": q["word"], "bit": q["bit"], "inverted": False}
        self.found = [dict(e) for e in self.table.values()]

    def test_the_columns_of_the_census(self) -> None:
        cols = P.columns(CENSUS)
        self.assertEqual((len(cols[("top", 26)]), len(cols[("bottom", 26)]), cols[("top", 26)][31], cols[("bottom", 36)][31]), (36, 36, 0xD1F, 0x40121F))
        where = P.column_of(CENSUS)
        self.assertEqual((where[0xD1F], where[0x40121F], len(where)), (("top", 26), ("bottom", 36), sum(1 for e in CENSUS["entries"] if e["block_type"] == 0)))

    def test_part_1_hit(self) -> None:
        said = P.held_by_part_1(self.doc, self.found, CENSUS)
        fdre = sum(8 for a in AT if a["kind_of_site"] == "SLICEM" and a["primitive"] == "FDRE")
        self.assertTrue(said["says"].startswith("hit: every place said for a SLICEM probe is a candidate, those of FDRE in the sense said"))
        self.assertEqual(said["slicem"], {"places_said": 888, "candidates_among_them": 888, "not_candidates": 0, "not_candidates_listed": [],
                                          "sense_said_for": fdre, "in_the_other_sense": 0, "in_the_other_sense_listed": []})
        self.assertEqual((fdre, said["slicel"]["candidates_that_are_no_place_said"], said["slicel"]["outside_them"], len(said["slicel"]["by_column"])), (232, 888, 0, 13))
        self.assertTrue(all(c["said"] == c["found"] for c in said["slicel"]["by_column"]))

    def test_part_1_misses(self) -> None:
        fdre = next(8 * a["site"] for a in AT if a["kind_of_site"] == "SLICEM" and a["primitive"] == "FDRE")
        fdse = next(8 * a["site"] for a in AT if a["kind_of_site"] == "SLICEM" and a["primitive"] == "FDSE")
        slicel = 8 * 111
        table = copy.deepcopy(self.table)
        table[fdre]["inverted"] = False                                     # a sense that was said, and is the other
        table[fdse]["inverted"] = False                                     # a sense that was not said: no miss
        table[fdre + 1]["bit"] = 31                                         # a place that is no candidate; the candidate it is instead lies in a column said for SLICEL probes
        table[slicel]["far"] = "0x00000000"                                 # a SLICEL probe in a column none was said for
        said = P.held_by_part_1(self.doc, list(table.values()), CENSUS)
        self.assertEqual((said["slicem"]["not_candidates"], [e["probe"] for e in said["slicem"]["not_candidates_listed"]], said["slicem"]["in_the_other_sense"],
                          [e["probe"] for e in said["slicem"]["in_the_other_sense_listed"]]), (1, [fdre + 1], 1, [fdre]))
        self.assertEqual((said["slicel"]["candidates_that_are_no_place_said"], said["slicel"]["outside_them"]), (889, 1))
        self.assertEqual(said["says"], "miss: 1 of 888 places said for the SLICEM probes are no candidates, 1 are in the other sense, and 1 of the 889 other candidates lie outside "
                                       "the columns said for the SLICEL probes")
        self.assertIn({"half": "top", "census_column": 0, "said": 0, "found": 1}, said["slicel"]["by_column"])
        nowhere = copy.deepcopy(self.table)
        nowhere[slicel]["far"] = "0x00c00000"                               # an address the census does not have
        said = P.held_by_part_1(self.doc, list(nowhere.values()), CENSUS)
        self.assertEqual((said["slicel"]["outside_them"], said["slicel"]["by_column"][-1]), (1, {"half": None, "census_column": None, "said": 0, "found": 1}))
        fewer = [e for p, e in self.table.items() if p != slicel]            # every candidate in a column said, and one column a probe short
        said = P.held_by_part_1(self.doc, fewer, CENSUS)
        self.assertEqual(said["says"], "miss: 0 of 888 places said for the SLICEM probes are no candidates, 0 are in the other sense, and 0 of the 887 other candidates lie outside "
                                       "the columns said for the SLICEL probes; the columns said do not each have as many as their probes")

    def test_each_miss_of_part_1_by_itself(self) -> None:
        """Each way part 1 can miss, alone: one of them is enough for no hit (the mutants of 59c249a; above, the misses
        come together). A candidate outside the columns said cannot come alone: the columns said then do not each have
        as many as their probes, and that by itself is no hit."""
        fdre = next(8 * a["site"] for a in AT if a["kind_of_site"] == "SLICEM" and a["primitive"] == "FDRE")
        sense = copy.deepcopy(self.table)
        sense[fdre]["inverted"] = False                                     # a sense that was said, and is the other
        said = P.held_by_part_1(self.doc, list(sense.values()), CENSUS)
        self.assertEqual(said["says"], "miss: 0 of 888 places said for the SLICEM probes are no candidates, 1 are in the other sense, and 0 of the 888 other candidates lie outside "
                                       "the columns said for the SLICEL probes")
        gone = [e for p, e in self.table.items() if p != fdre]               # a place said that is no candidate, and nothing else
        said = P.held_by_part_1(self.doc, gone, CENSUS)
        self.assertEqual((said["slicem"]["not_candidates"], said["slicel"]["outside_them"], all(c["said"] == c["found"] for c in said["slicel"]["by_column"])), (1, 0, True))
        self.assertEqual(said["says"], "miss: 1 of 888 places said for the SLICEM probes are no candidates, 0 are in the other sense, and 0 of the 888 other candidates lie outside "
                                       "the columns said for the SLICEL probes")

    def test_a_prediction_that_is_not_made_as_part_0_writes_one_holds_nothing(self) -> None:
        """The review of 59c249a, point 6: `{"sites": [None]}` came out of part 1's side as an AttributeError, which no
        chain took. What is held against anything is first asked whether it is a prediction."""
        self.assertEqual(len(P.sites_said(self.doc)), st.SITES)
        site = lambda k, **to: dict(self.doc, sites=[dict(s, **to) if j == k else s for j, s in enumerate(self.doc["sites"])])   # noqa: E731
        probe = lambda **to: site(0, probes=[dict(p, **to) if j == 3 else p for j, p in enumerate(self.doc["sites"][0]["probes"])])   # noqa: E731
        for name, doc, says in (
                ("no document", [], "it has no list of sites"), ("no sites", {"schema": "s3_4_prediction"}, "it has no list of sites"), ("sites that are none", {"sites": None}, "it has no list of sites"),
                ("a site that is none", {"sites": [None]}, "None is no site with its kind of flip-flop, its half and its column of the census"),
                ("a site whose number is `true`", site(1, site=True), "is no site with"), ("a site the design has not", site(1, site=st.SITES), "is no site with"),
                ("a site without its column", site(5, census_column=None), "is no site with"), ("a site without its half", site(5, half=None), "is no site with"),
                ("a site without its kind of flip-flop", {"sites": [{k: v for k, v in self.doc["sites"][0].items() if k != "primitive"}]}, "is no site with"),
                ("a site twice", dict(self.doc, sites=self.doc["sites"] + self.doc["sites"][:1]), "a site is in it twice"),
                ("seven probes", site(0, probes=self.doc["sites"][0]["probes"][:7]), "SLICE_X16Y0 has not the eight probes of a site"),
                ("probes that are none", site(0, probes=None), "SLICE_X16Y0 has not the eight probes of a site"),
                ("a probe that is none", site(0, probes=[None] * 8), "SLICE_X16Y0 has what is no place for its probe 0"),
                ("a probe of another site", probe(probe=11), "has what is no place for its probe 3"), ("a bit that is `true`", probe(bit=True), "has what is no place for its probe 3"),
                ("a bit no word has", probe(bit=32), "has what is no place for its probe 3"), ("a word below the first", probe(word=-1), "has what is no place for its probe 3"),
                ("a frame that is a number", probe(far=0x121F), "has what is no place for its probe 3"), ("a sense that is a number", probe(inverted=1), "has what is no place for its probe 3"),
                ("no word of the sense at all", site(0, probes=[{k: v for k, v in p.items() if k != "inverted"} for p in self.doc["sites"][0]["probes"]]), "has what is no place for its probe 0")):
            with self.subTest(name):
                for held in (lambda d: P.held_by_part_1(d, self.found, CENSUS), lambda d: P.held_by_part_2(d, self.table, CENSUS), P.places, P.slicel_columns):
                    with self.assertRaisesRegex(ValueError, "the prediction is not made as part 0 writes it: .*" + says):
                        held(doc)
        self.assertEqual(self.doc["sites"][0]["name"], "SLICE_X16Y0")

    def test_of_how_many_probes_a_sense_was_said_does_not_depend_on_what_was_found(self) -> None:
        """The review of 59c249a, point 4: the count was made only of the probes that had a place, so a table with none
        said "0 of 0 in the sense said"."""
        none = P.held_by_part_2(self.doc, {}, CENSUS)
        self.assertEqual(none["slicem"], {"probes": 888, "found": 0, "at_the_place_said": 0, "sense_said_for": 232, "in_the_sense_said": 0})
        self.assertEqual(none["says"], "miss: 0 of 888 SLICEM probes are at the place said, 0 of 232 in the sense said, and 0 of 888 SLICEL probes are in the column said")
        fdre = [p for p in sorted(self.table) if AT[p // 8]["kind_of_site"] == "SLICEM" and AT[p // 8]["primitive"] == "FDRE"]
        half = P.held_by_part_2(self.doc, {p: e for p, e in self.table.items() if p not in fdre[:100]}, CENSUS)
        self.assertEqual((half["slicem"]["found"], half["slicem"]["sense_said_for"], half["slicem"]["in_the_sense_said"]), (788, 232, 132))
        self.assertEqual(P.held_by_part_1(self.doc, self.found, CENSUS)["slicem"]["sense_said_for"], 232, "as part 1's side counts them")

    def test_part_2_hit_and_misses(self) -> None:
        said = P.held_by_part_2(self.doc, self.table, CENSUS)
        self.assertEqual(said["says"], "hit: every SLICEM probe is at the place said, those of FDRE in the sense said, and every SLICEL probe is in the column said")
        self.assertEqual((said["slicem"], said["slicel"], said["not_where_it_said"]),
                         ({"probes": 888, "found": 888, "at_the_place_said": 888, "sense_said_for": 232, "in_the_sense_said": 232}, {"probes": 888, "found": 888, "in_the_column_said": 888}, 0))
        self.assertEqual({k: (v["slicem_probes"], v["at_the_place_said"], v["inverted"], v["as_it_is"]) for k, v in said["by_kind"].items()},
                         {f: (n, n, n, 8 * sum(1 for a in AT if a["kind_of_site"] == "SLICEL" and a["primitive"] == f))
                          for f in ("FDRE", "FDSE", "FDCE", "FDPE") for n in (8 * sum(1 for a in AT if a["kind_of_site"] == "SLICEM" and a["primitive"] == f),)})
        fdre = next(8 * a["site"] for a in AT if a["kind_of_site"] == "SLICEM" and a["primitive"] == "FDRE")
        table = copy.deepcopy(self.table)
        table[fdre]["inverted"] = False
        table[fdre + 1], table[fdre + 2] = table[fdre + 2], table[fdre + 1]  # two probes of one site the other way round: part 1 could not have seen it
        table[8 * 111]["far"] = "0x00000000"
        del table[8 * 112]
        said = P.held_by_part_2(self.doc, table, CENSUS)
        self.assertEqual(said["says"], "miss: 886 of 888 SLICEM probes are at the place said, 231 of 232 in the sense said, and 886 of 888 SLICEL probes are in the column said")
        self.assertEqual((said["slicel"]["found"], said["not_where_it_said"], [e["probe"] for e in said["not_where_it_said_listed"]]), (887, 3, [fdre + 1, fdre + 2, 8 * 111]))
        self.assertEqual(said["not_where_it_said_listed"][2]["said"], f"column {self.doc['sites'][111]['census_column']} of the half {self.doc['sites'][111]['half']}")
        self.assertEqual(P.held_by_part_1(self.doc, list(table.values()), CENSUS)["slicem"]["not_candidates"], 0, "the two the other way round are a hit for part 1")
        sense = copy.deepcopy(self.table)                                   # a sense missed, and nothing else (the mutants of 59c249a)
        sense[fdre]["inverted"] = False
        said = P.held_by_part_2(self.doc, sense, CENSUS)
        self.assertEqual(said["says"], "miss: 888 of 888 SLICEM probes are at the place said, 231 of 232 in the sense said, and 888 of 888 SLICEL probes are in the column said")


if __name__ == "__main__":
    unittest.main()
