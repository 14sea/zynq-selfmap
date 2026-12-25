"""BRAM.12 to BRAM.14: what is said beforehand (host/bramw_predict.py; docs/bram_plan.md, sections 39 and 41) — over the
made-up device (tests/bramw_made_up.py), and the prediction as it is stored for the board."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramb_states as bs  # noqa: E402
import bramw_made_up as M  # noqa: E402
import bramw_predict as P  # noqa: E402
import bramw_states as st  # noqa: E402
from bramw_made_up import clean, judged, once, plan  # noqa: E402

MADE_UP = [(12, 0), (12, 1), (13, 0), (13, 1), (13, 2), (14, 0), (14, 1)]


def said() -> dict:
    return once("what is said of the made-up bram_b", lambda: P.predict(M.design(), M.census(), M.table(), {c: M.base(c) for c in ("w0", "w19")}, M.check_map(), {"made": "up"}, MADE_UP))


def of(step: int, index: int) -> dict:
    return said()["runs"][MADE_UP.index((step, index))]


class Said(unittest.TestCase):
    def test_its_form(self):
        s = said()
        self.assertEqual({k: v for k, v in s.items() if k != "runs"},
                         {"schema": "bramw_prediction", "schema_version": 1, "label": "half-open", "design": "bram_b", "rests_on": {"made": "up"},
                          "not_said": "what a write's transfer leaves in the status; whether an output of a memory moves; anything of a frame a run does not read"})
        for (step, index), r in zip(MADE_UP, s["runs"]):
            p = plan(step, index)
            self.assertEqual((r["set"], r["kind"], r["content"], r["states"], r["records"], len(r["writes"]), "the_second_frame_of_a_stream" in r),
                             (st.set_name(step, index), st.kind_of(step, index), st.CONTENT[step], [x["name"] for x in p["states"]], p["records"], p["writes"], (step, index) == (13, 2)))
        self.assertEqual(json.loads(json.dumps(s)), s, "it is written out as it is")

    def test_the_writes_and_what_the_design_reads_after_each(self):
        d = M.design()
        for step, index in ((13, 0), (13, 1), (14, 0), (14, 1)):
            p, r = plan(step, index), of(step, index)
            words = list(bs.words_of(d, st.CONTENT[step]))
            over: set = set()
            for e, ((n, back), row) in enumerate(zip(p["schedule"], r["writes"])):
                c = p["cells"][n]
                at = c["half"] * M.WORDS + c["index"]
                words[at] ^= 1 << c["bit_of_word"]
                over ^= {at}
                wb = bs.word_b(words[at], c["port_b"]["t"], d["ram"]["halves"][c["half"]]["width_b"], 16)
                self.assertEqual(row, {"write": e, "frame": f"{c['address']:#010x}", "turns_over": {"word": c["word"], "bit": c["bit"], "in_the_second_frame_of_its_stream": False},
                                       "cell": {"name": c["name"], "index": c["index"], "bit_of_word": c["bit_of_word"], "parity": c["parity"], "holds": c["loaded"],
                                                "port_b_shows_it": c["port_b"]["shows"]},
                                       "turns_it": "back" if back else "over",
                                       "then": {"port_a": [f"{words[at] & 0xFFFF:#x}", f"{words[at] >> 16:#x}"], "port_b": [f"{wb & 0xFF:#x}", f"{wb >> 8:#x}"],
                                                "words_unlike_the_content": len(over)}}, (step, index, e))
            self.assertEqual(over, set())
        self.assertEqual(max(row["then"]["words_unlike_the_content"] for row in of(14, 0)["writes"]), 4, "the last cell of each of the four pairs stands turned over together")
        for index in (0, 1):
            self.assertEqual(of(12, index)["writes"], [{"write": e, "frame": f"{w['address']:#010x}", "turns_over": None, "cell": None, "turns_it": None,
                                                        "then": {"words_unlike_the_content": 0}} for e, w in enumerate(plan(12, index)["write"])])

    def test_a_clean_run_is_as_said(self):
        for step, index in MADE_UP:
            r, (_, v) = of(step, index), clean(step, index)
            b = v["bit_5"]
            self.assertEqual((r["bit_5"]["shows_after_records"], r["bit_5"]["nothing_said_of_records"], r["bit_5"]["records_said_of"]),
                             (b["said_to_show_after_records"], b["nothing_said_of_records"], len(plan(step, index)["states"]) * len(plan(step, index)["reads"]) + 3 * plan(step, index)["writes"]),
                             (step, index))
            self.assertEqual(b["shown_after_records"], r["bit_5"]["shows_after_records"])
            for n, row in enumerate(v["table"] if step != 12 else []):
                c = plan(step, index)["cells"][n]
                mine = [w for w in r["writes"] if w["cell"] == r["writes"][row["writes"][0]]["cell"] and w["write"] in row["writes"]]
                part, bit = (1, c["bit_of_word"] - 16) if c["parity"] else (0, c["bit_of_word"])
                self.assertEqual([int(w["then"]["port_a"][part], 16) >> bit & 1 for w in mine], [x["value"] for x in row["the_design_read"]["A"][1:]], (step, index, n))
        self.assertTrue(any(of(13, 0)["bit_5"]["shows_after_records"]) and len(of(13, 0)["bit_5"]["shows_after_records"]) < of(13, 0)["bit_5"]["records_said_of"])

    def test_both_answers_of_the_run_on_the_second_frame(self):
        p, r = plan(13, 2), of(13, 2)
        c = p["cells"][0]
        two = r["the_second_frame_of_a_stream"]
        self.assertEqual((two["said"], sorted(two), sorted(two["if_it_is_written"])), ("not written", ["if_it_is_written", "said"], ["bit_5", "writes"]))
        self.assertEqual([w["turns_over"] for w in r["writes"]], [{"word": c["word"], "bit": c["bit"], "in_the_second_frame_of_its_stream": True}] * 2
                         + [{"word": c["word"], "bit": c["bit"], "in_the_second_frame_of_its_stream": False}] * 2)
        self.assertEqual([w["frame"] for w in r["writes"]], [f"{c['address'] - 1:#010x}"] * 2 + [f"{c['address']:#010x}"] * 2)
        self.assertEqual(([w["then"]["words_unlike_the_content"] for w in r["writes"]], [w["then"]["words_unlike_the_content"] for w in two["if_it_is_written"]["writes"]]),
                         ([0, 0, 1, 0], [1, 0, 1, 0]))
        self.assertEqual([{k: x for k, x in w.items() if k != "then"} for w in two["if_it_is_written"]["writes"]], [{k: x for k, x in w.items() if k != "then"} for w in r["writes"]])
        self.assertNotEqual(two["if_it_is_written"]["bit_5"], r["bit_5"])
        v = judged(13, 2, M.Run(p, "wpad@1,wpad@2"))
        self.assertEqual((v["run"]["the_second_frame_of_a_stream"], v["bit_5"]["said_to_show_after_records"], v["bit_5"]["as_said"]),
                         ("written", two["if_it_is_written"]["bit_5"]["shows_after_records"], True), "a device that writes it is held to the other")

    def test_where_the_map_has_no_word(self):
        partial = dict(M.check_map())
        partial["columns"] = [None if place == 32 * 4 + 17 else c for place, c in enumerate(partial["columns"])]
        r = P.predict(M.design(), M.census(), M.table(), {"w0": M.base("w0")}, partial, {}, [(12, 0)])["runs"][0]
        self.assertEqual((r["bit_5"]["shows_after_records"], len(r["bit_5"]["nothing_said_of_records"]), r["bit_5"]["records_said_of"]), ([], 27, 27))

    def test_frames_of_another_content_are_refused(self):
        with self.assertRaisesRegex(ValueError, "the frames given were stored with the memories holding w19; the run has w0"):
            P.of_run(13, 0, M.design(), M.census(), M.table(), M.base("w19"), P.check_word.Check(M.check_map()))
        with self.assertRaisesRegex(ValueError, "there is no run 3 of BRAM.13"):
            P.predict(M.design(), M.census(), M.table(), {"w0": M.base("w0")}, M.check_map(), {}, [(13, 3)])


class Stored(unittest.TestCase):
    def test_what_is_stored_is_what_the_program_gives(self):
        now = once("what is said of the board's runs", P.now)
        stored = json.loads(P.STORED.read_text())
        self.assertEqual(stored, json.loads(json.dumps(now)))
        self.assertEqual(P.STORED.read_text(), json.dumps(now, indent=1) + "\n", "byte for byte what the command prints")
        self.assertIn(f"`{hashlib.sha256(P.STORED.read_bytes()).hexdigest()}`", (P.STORED.parent / "README.md").read_text())
        self.assertEqual((P.STORED.parent.name, [r["set"] for r in stored["runs"]], sum(len(r["writes"]) for r in stored["runs"])),
                         ("bramw_prediction_2026-12-25", list(st.SETS), 1 + 4 + 6 + 6 + 4 + 15 * 64))
        self.assertEqual((stored["rests_on"]["table_sha256"], stored["rests_on"]["frames"], sorted(stored["rests_on"])),
                         (hashlib.sha256(st.TABLE.read_bytes()).hexdigest(), {"w0": [f"evidence/bram_6_17A6/run0{k}" for k in range(3)], "w19": [f"evidence/bram_8_17A6/run0{k}" for k in range(3)]},
                          ["check_word_sha256", "frames", "table_sha256"]))
        self.assertEqual(stored["rests_on"]["check_word_sha256"], hashlib.sha256(P.check_word.MAP.read_bytes()).hexdigest())
        for r in stored["runs"]:                          # on the board the check bits of no frame with cells fit: bit 5 is said after every record that reads frames
            self.assertEqual((len(r["bit_5"]["shows_after_records"]), r["bit_5"]["nothing_said_of_records"]), (r["bit_5"]["records_said_of"], []), r["set"])
        self.assertEqual(stored["runs"][4]["the_second_frame_of_a_stream"]["said"], "not written")
        cells = [(w["cell"]["name"], w["cell"]["index"], w["cell"]["bit_of_word"]) for r in stored["runs"][5:] for w in r["writes"] if w["turns_it"] == "over"]
        self.assertEqual((len(cells), len(set(cells)), len({name for name, _, _ in cells})), (480, 480, 120))

    def test_the_command(self):
        out = io.StringIO()
        with mock.patch.object(P, "now", lambda: {"said": [1, 2]}), contextlib.redirect_stdout(out):
            self.assertEqual(P.main(), 0)
        self.assertEqual(out.getvalue(), '{\n "said": [\n  1,\n  2\n ]\n}\n')
        for error in (FileNotFoundError("no table.json"), ValueError("the table is not the file its description names")):
            out = io.StringIO()
            with mock.patch.object(P, "now", mock.Mock(side_effect=error)), contextlib.redirect_stdout(out):
                self.assertEqual(P.main(), 2)
            self.assertEqual(out.getvalue().strip(), f"REFUSED: nothing can be said from what is stored: {error}")


if __name__ == "__main__":
    unittest.main()
