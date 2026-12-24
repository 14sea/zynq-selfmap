"""BRAM.6 to BRAM.10, the chains of the six steps on the pretend board over the made-up device — docs/bram_plan.md,
sections 23 to 25 — and the seventh, BRAM.9e, made over them (section 30). Nothing here touches a board."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramb_chain as C  # noqa: E402
import bramb_decode as D  # noqa: E402
import bramb_made_up as M  # noqa: E402
import bramb_q as Q  # noqa: E402
import bramb_states as st  # noqa: E402
import scratch_dirs  # noqa: E402
from s2_5_made_up import once  # noqa: E402

FREE = lambda p: ""   # noqa: E731  everything is taken as committed
S = st.SWEEP
E = st.EDGE
SIX = C.ORDER[:6]                                                      # the chains of sections 23 to 25; the seventh is made over all of them
ELSEWHERE = (M.ROWS[0][1] + (2 << 7) + 6, 20, 30)                      # a place in the seventh frame of a column, which holds no cell


class Chains(unittest.TestCase):
    """All six chains over the made-up device. The runs of the whole are made once; each test has its own copy."""

    KNOWN = dict({k: v for k, v in M.known_for(6, 0, ctl0_in_s2_2=M.CTL0).items() if k != "bram_run"}, bram_a=M.bram_a(), check=M.check())

    @staticmethod
    def dirs(at: Path) -> dict:
        return {s: at / st.NAME[s] for s in C.ORDER}

    @classmethod
    def runner(cls, at: Path, per_run: dict | None = None, known: dict | None = None, **every):
        def run(name: str, out: Path) -> None:
            step, index = st.SETS[name]
            k = dict(known or cls.KNOWN, bram_run=st.kind_of(step, index))
            if step in (7, 9, S, E):
                k["candidates"] = json.loads((at / "6" / "candidates.json").read_text())
            if step == 10:
                k["candidates"] = json.loads((at / "10" / "q.json").read_text())
            M.run_board(name, out, k, **{**every, **((per_run or {}).get(out.name, {}))})
        return run

    @classmethod
    def drive(cls, at: Path, step: int, **kw) -> dict:
        dirs = cls.dirs(at)
        per_run, known, words = kw.pop("per_run", None), kw.pop("known", None) or cls.KNOWN, kw.pop("words", True)
        device = {k: kw.pop(k) for k in ("shows", "fault", "checked", "dna") if k in kw}
        before, why = C.up_to(step, dirs, known, kw.get("committed", FREE))
        if step == 10 and words and not why and not (dirs[10] / "q.json").exists():     # what host/bramb_q.py --write does
            dirs[10].mkdir(parents=True, exist_ok=True)
            (dirs[10] / "q.json").write_text(json.dumps(cls.words(before, known), indent=1) + "\n")
        kw.setdefault("committed", FREE)
        return C.drive(step, dirs[step], C.built_sets(step), known, cls.runner(at, per_run, known, **device), before, why, **kw)

    @staticmethod
    def words(before: dict, known: dict) -> dict:
        return C.words_for(known, before[7]["closing"]["_table"], before[6]["closing"]["_zero"], before[6]["closing"]["_found"])

    @classmethod
    def made(cls, upto: int = 10, **kw) -> Path:
        def make() -> Path:
            M.prepared()
            at = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))
            for step in C.ORDER[:C.ORDER.index(upto) + 1]:
                a = cls.drive(at, step, **kw)
                if a["state"] != "complete":
                    raise AssertionError((step, a["state"], a.get("why"), a.get("held")))
            return at
        return make() if kw else once(f"the chains of bram_b up to {upto}", make)

    def copy(self, upto: int = 10) -> Path:
        at = Path(scratch_dirs.mkdtemp(prefix="smcopybramb_")) / "c"
        shutil.copytree(self.made(upto), at)
        return at

    def look(self, at: Path, step: int, known: dict | None = None) -> dict:
        before, _ = C.up_to(step, self.dirs(at), known or self.KNOWN, FREE)
        return C.assess(step, self.dirs(at)[step], C.built_sets(step), known or self.KNOWN, before)

    # ------------------------------------------------------------------------------------------ the whole
    def test_the_six_chains_over_the_made_up_device(self) -> None:
        at = self.made()
        six, seven, eight, nine, sweep, ten = (self.look(at, s) for s in SIX)
        self.assertEqual([(a["step"], a["state"], len(a["runs"]), a["runs_planned"]) for a in (six, seven, eight, nine, sweep, ten)],
                         [("bram_6", "complete", 3, 3), ("bram_7", "complete", 6, 6), ("bram_8", "complete", 3, 3), ("bram_9", "complete", 3, 3),
                          ("bram_9s", "complete", 1, 1), ("bram_10", "complete", 1, 1)])
        self.assertEqual([r["set"] for r in seven["runs"]], [f"bram_7_{k:02d}" for k in range(6)])
        self.assertEqual([r["states"] for r in six["runs"]], [["as loaded", "zero", "one"]] * 3)
        c = six["closing"]
        self.assertEqual((c["outcome"], c["candidates"], c["candidates_inverted"], c["cells_in_the_design"], c["frames_read"], c["runs_of_step_7"]),
                         ("1: the 1728 candidates are the places of the table of BRAM.2, none more, none fewer, none inverted otherwise", 1728, 0, 1728, 70, 6))
        self.assertEqual(c["held_to_the_table_of_bram_a"]["the_same"], True)
        self.assertEqual([(x["half"], x["column"], x["candidates"]) for x in c["columns"]], [(h, col, 288) for h in ("bottom", "top") for col in (2, 3, 4)])
        self.assertEqual(c["what_else_the_frames_hold"]["in_how_many_frames_by_place"], {f"word {w}, bit 17": 42 for w in M.TEN_WORDS})
        self.assertEqual(c["the_reads_left_the_memories_alone"], True)
        self.assertEqual(c["bit_5_shown_after_reads"], {"as loaded": 12, "zero": 12, "one": 12}, "by the made-up check: after every read that delivers a frame with cells — two of the three of a column")
        c = seven["closing"]
        self.assertEqual((c["outcome"], c["cells_with_one_place"], c["spelled_no_cell"], c["without"], c["several"]),
                         ("3: every candidate spells the number of a cell and every one of the 1728 cells is spelled once", 1728, 0, 0, 0))
        self.assertEqual({m: (x["holds"], x["as_the_table_says"]) for m, x in c["held_to_the_words_beside_the_digits"].items()}, {"w1": (True, 1728), "w2": (True, 1728)})
        d = M.design()
        for n in M.numbers():
            self.assertEqual(D.place_of(c["_table"][D.index_of(d, n)]), (*M.at(n), False))
        c = eight["closing"]
        self.assertEqual((c["outcome"], c["confirmed"]["holds"], c["confirmed"]["content"], c["as_loaded"]["holds"], c["as_loaded"]["content"]),
                         ("all 1728 cells read as the table says, under w19 and as loaded", True, "w19", True, "w0"))
        both = c["the_two_designs_on_one_another"]
        self.assertEqual((both["places_in_both_tables"], both["every_site_is_two_halves"], both["one_rule_for_every_site"], both["the_rule_is_one_for_every_address"], len(both["rule"])),
                         (1728, True, True, True, 36))
        self.assertEqual([s["halves_by_number"] for s in both["sites"]], [[2 * s, 2 * s + 1] for s in range(6)])
        c = sweep["closing"]
        self.assertEqual((c["words_the_design_found_unlike"], c["the_memories_held_the_content_afterwards"], c["frames_held_to_the_table"]["holds"], c["log"]), (0, True, True, []))
        self.assertGreater(c["passes_of_the_design_over_its_memories"], 0)
        self.assertIn("nothing differs", c["outcome"])
        self.assertEqual(c["the_reads_left_the_memories_alone"], None)
        c = ten["closing"]
        self.assertEqual(c["outcome"], "q: bit 5 after 0 of 12 reads, as the map says; q, a cell more: bit 5 after 3 of 12 reads, as the map says; "
                                       "zero: bit 5 after 12 of 12 reads, as the map says")
        self.assertEqual(c["the_map_holds_on_this_side"], True)
        self.assertEqual({n: (s["frames_with_cells_whose_check_is_what_their_content_gives"], s["frames_with_cells"], s["frames_held_to_the_table"]["holds"]) for n, s in c["states"].items()},
                         {"q": (36, 36, True), "q, a cell more": (33, 36, True), "zero": (0, 36, True)})
        self.assertEqual(len({r["die"] for a in (six, seven, eight, nine, sweep, ten) for r in a["runs"]}), 1)

    def test_the_outputs_part_by_part(self) -> None:
        at = self.made()
        c = self.look(at, 9)["closing"]
        self.assertEqual(c["problems"], [])
        self.assertEqual([(p["run"], p["part"], p["reads"], p["frames"], p["halves_with_a_cell_in_a_frame_read"], p["events"], p["halves_whose_output_moved"], p["logged"]) for p in c["parts"]],
                         [("run00", st.PART_NAMES[0], 6, 14, 0, 0, {"A": [], "B": []}, 0), ("run01", st.PART_NAMES[1], 3, 7, 2, 1, {"A": [1], "B": []}, 1),
                          ("run02", st.PART_NAMES[2], 7, 17, 0, 0, {"A": [], "B": []}, 0)])
        self.assertEqual(c["said_beforehand_and_whether_it_held"],
                         {"the outputs that move are those of the memories whose frames are read, and of no other": True,
                          "reads of columns without memories and of block type 0 move none": True,
                          "what a moved output shows is a word of its own memory whose cells lie in a frame of that read": True})
        (e,) = c["parts"][1]["log"]
        content = st.words_of(M.design(), "w3")
        self.assertEqual((e["half"], e["port_a"], e["port_b"], e["addresses_of_the_half_that_hold_what_port_a_showed"], content[8 + e["the_first"][0]] == int(e["shown_a"], 16)),
                         (1, True, False, 1, True))
        self.assertEqual((e["a_cell_of_theirs_lies_in_a_frame_read"], 0 < e["of_the_time_between_the_counter_s_two_readings"] < 1), (True, True))
        self.assertTrue(set(e["reads_that_deliver_a_cell_of_theirs"]) <= {0, 1, 2} and e["reads_that_deliver_a_cell_of_theirs"])
        self.assertEqual((c["parts"][1]["moved_with_no_cell_in_a_frame_read"], c["parts"][1]["had_a_cell_in_a_frame_read_and_did_not_move"]), ([], 1))
        self.assertIn("one column with candidates: 1 output(s) of port A moved and 0 of port B", c["outcome"])
        self.assertEqual(c["halves_whose_output_moved"], {"w3": {"A": [1], "B": []}})
        self.assertEqual(c["an_output_moved"], {"w3": {"runs": 1, "of": 3}})

    def test_a_guess_of_the_outputs_that_does_not_hold_halts_nothing(self) -> None:
        guesses = ("the outputs that move are those of the memories whose frames are read, and of no other",
                   "reads of columns without memories and of block type 0 move none",
                   "what a moved output shows is a word of its own memory whose cells lie in a frame of that read")
        at = self.copy(8)
        a = self.drive(at, 9, per_run={"run00": {"fault": "hmoved@3"}, "run01": {"fault": "hshows,hmovesb"}})     # an output moves where no memory was read; and one shows no word of its memory
        c = a["closing"]
        self.assertEqual((a["state"], c["problems"]), ("complete", []))
        self.assertEqual([c["said_beforehand_and_whether_it_held"][g] for g in guesses], [False, False, False])
        self.assertEqual((c["parts"][0]["moved_with_no_cell_in_a_frame_read"], c["parts"][0]["halves_whose_output_moved"]), ([1], {"A": [1], "B": []}))
        shown = [e for e in c["parts"][1]["log"] if e["port_a"]]
        self.assertTrue(shown and not any(e["a_cell_of_theirs_lies_in_a_frame_read"] or e["addresses_of_the_half_that_hold_what_port_a_showed"] for e in shown))
        self.assertTrue(c["parts"][1]["halves_whose_output_moved"]["B"])
        self.assertEqual((sorted(set(c["parts"][1]["halves_whose_output_moved"]["A"]) | set(c["parts"][1]["halves_whose_output_moved"]["B"])),
                          c["parts"][1]["had_a_cell_in_a_frame_read_and_did_not_move"]), ([0, 1], 0), "a half moved if either port's output did")
        self.assertTrue(any(e["port_b"] and "the_first" not in e for e in c["parts"][1]["log"] if not e["port_a"]), "of what port B showed nothing more is asked")
        out = json.loads((at / "9" / "outputs.json").read_text())
        self.assertEqual(out["said_beforehand_and_whether_it_held"], c["said_beforehand_and_whether_it_held"])
        table = M.table_of()                                            # port B's output alone, of a half with no cell in a frame read: that half moved
        elsewhere = next(e for e in self.KNOWN["census"]["entries"] if e["block_type"] == 1 and int(e["far"], 16) not in {p >> 13 for p in table})
        run = {"dir": "run00", "part": st.PART_NAMES[0], "_reads": [(int(elsewhere["far"], 16), 1)],
               "memory": {"states": [{"counter": ["0x00000010", "0x00000020"], "outputs": {"events": 1, "logged": 1, "moved_a": [], "moved_b": [5], "log": []}}]}}
        alone = C.close_9([run], table, self.KNOWN)
        self.assertEqual((alone["parts"][0]["moved_with_no_cell_in_a_frame_read"], alone["parts"][0]["halves_with_a_cell_in_a_frame_read"], alone["said_beforehand_and_whether_it_held"][guesses[0]]),
                         ([5], 0, False))
        at = self.copy(8)
        c = self.drive(at, 9, fault="hstays")["closing"]                # nothing moves anywhere: nothing to say of what an output shows
        self.assertEqual([c["said_beforehand_and_whether_it_held"][g] for g in guesses], [True, True, None])

    def test_what_the_design_counts_in_use_halts_nothing(self) -> None:
        at = self.copy(9)
        a = self.drive(at, S, per_run={"run00": {"fault": "hsweep@4"}})
        c = a["closing"]
        self.assertEqual((a["state"], c["words_the_design_found_unlike"], c["the_memories_held_the_content_afterwards"]), ("complete", 3, True))
        self.assertEqual(c["outcome"], "the design found 3 word(s) unlike the content while the frames were read")
        content = st.words_of(M.design(), "w3")
        self.assertEqual([(e["run"], e["entry"], e["half"], e["address_asked"], e["word_of_the_content_there"]) for e in c["log"]],
                         [("run00", k, 3, k, f"{content[3 * 8 + k]:#07x}") for k in range(3)])
        self.assertTrue(all(e["word_got"] != e["word_of_the_content_there"] for e in c["log"]))
        said = c["said_beforehand_and_whether_it_held"]
        self.assertEqual(said["a word the sweep finds unlike is a word of the same memory"], all(e["addresses_of_the_half_that_hold_the_word_got"] for e in c["log"]))
        self.assertEqual(said["and one whose cells lie in a frame that was read"], all(e["a_cell_of_theirs_lies_in_a_frame_read"] for e in c["log"]))
        wrote = json.loads((at / "9s" / "in_use.json").read_text())
        self.assertEqual((wrote["schema"], wrote["words_the_design_found_unlike"], len(wrote["log"])), ("bram_9s_in_use", 3, 3))
        self.assertEqual(self.look(at, 10)["state"], "waits", "and step 10 may follow: its words are not written yet")

    GUESS = ("the outputs of port A that moved are those of the memories with a cell in a frame read or in the frame after the last frame of a read, "
             "and those of port B that moved are among them")

    def test_the_last_read_of_a_column_taken_away_and_alone(self) -> None:
        """BRAM.9e over the made-up device, made over the six chains. On the twin no read goes on into the frame after
        it and one output moves in a column that is read: what was said beforehand does not hold of two parts, and
        the chain is complete."""
        at = self.copy()
        a = self.drive(at, E)
        c = a["closing"]
        self.assertEqual((a["state"], a["step"], a["runs_planned"], [r["set"] for r in a["runs"]], [r["part"] for r in a["runs"]], [r["states"] for r in a["runs"]], c["problems"]),
                         ("complete", "bram_9e", 3, ["bram_9e_0", "bram_9e_1", "bram_9e_2"], list(st.EDGE_NAMES), [["w3"]] * 3, []))
        row = M.ROWS[0][1]
        self.assertEqual([(p["run"], p["part"], p["reads"], p["frames"], p["first"], p["last"], p["frames_after_the_last_frame_of_a_read_that_were_not_read"]) for p in c["parts"]],
                         [("run00", st.EDGE_NAMES[0], 5, 13, f"{row:#010x}", f"{row + 0x85:#010x}", [f"{row + 0x86:#010x}"]),
                          ("run01", st.EDGE_NAMES[1], 1, 1, f"{row + 0x86:#010x}", f"{row + 0x86:#010x}", [f"{row + 0x100:#010x}"]),
                          ("run02", st.EDGE_NAMES[2], 2, 6, f"{row + 0x100:#010x}", f"{row + 0x105:#010x}", [f"{row + 0x106:#010x}"])])
        self.assertEqual([(p["halves_with_a_cell_in_a_frame_read"], p["halves_with_a_cell_in_a_frame_after_and_in_none_read"], p["halves_whose_output_moved"], p["events"], p["logged"],
                           p["moved_with_no_cell_in_a_frame_read_or_after"], p["port_a_did_not_move"]) for p in c["parts"]],
                         [([], [], {"A": [], "B": []}, 0, 0, [], {"with_a_cell_in_a_frame_read": [], "with_a_cell_in_a_frame_after": []}),
                          ([], [0, 1], {"A": [], "B": []}, 0, 0, [], {"with_a_cell_in_a_frame_read": [], "with_a_cell_in_a_frame_after": [0, 1]}),
                          ([0, 1], [], {"A": [1], "B": []}, 1, 1, [], {"with_a_cell_in_a_frame_read": [0], "with_a_cell_in_a_frame_after": []})])
        self.assertEqual(c["said_beforehand_and_whether_it_held"], {f"{name}: {self.GUESS}": held for name, held in zip(st.EDGE_NAMES, (True, False, False))})
        (e,) = c["parts"][2]["log"]
        self.assertEqual((sorted(e), e["half"], e["port_a"], e["port_b"], 0 < e["of_the_time_between_the_counter_s_two_readings"] < 1),
                         (["a_cell_of_theirs_lies_in_a_frame_after", "a_cell_of_theirs_lies_in_a_frame_read", "addresses_of_the_half_that_hold_what_port_a_showed", "counter", "entry", "half",
                           "of_the_time_between_the_counter_s_two_readings", "port_a", "port_b", "shown_a", "shown_b", "the_first"], 1, True, False, True))
        content = st.words_of(M.design(), "w3")                         # what it showed is a word of its own memory, whose cells lie in the frames that were read
        self.assertEqual((e["addresses_of_the_half_that_hold_what_port_a_showed"], content[8 + e["the_first"][0]] == int(e["shown_a"], 16),
                          e["a_cell_of_theirs_lies_in_a_frame_read"], e["a_cell_of_theirs_lies_in_a_frame_after"]), (1, True, True, False))
        self.assertEqual(c["outcome"], "; ".join(f"{name}: {n} output(s) of port A moved and 0 of port B" for name, n in zip(st.EDGE_NAMES, (0, 0, 1))))
        self.assertEqual((c["the_reads_left_the_memories_alone"], c["an_output_moved"], c["halves_whose_output_moved"]), (True, {"w3": {"runs": 1, "of": 3}}, {"w3": {"A": [1], "B": []}}))
        wrote = json.loads((at / "9e" / "last_read.json").read_text())
        self.assertEqual((wrote["schema"], wrote["label"], [r["set"] for r in wrote["runs"]], wrote["parts"], wrote["said_beforehand_and_whether_it_held"], wrote["outcome"]),
                         ("bram_9e_last_read", "half-open", ["bram_9e_0", "bram_9e_1", "bram_9e_2"], c["parts"], c["said_beforehand_and_whether_it_held"], c["outcome"]))
        self.assertTrue(wrote["what"].startswith("the content and the states of step 9, the reads of a state those of a part of step 9 without the read that ends with the last frame of a column"))
        chain = json.loads((at / "9e" / "chain.json").read_text())
        self.assertEqual((chain["state"], chain["step"], sorted(p.name for p in (at / "9e").iterdir() if p.name.startswith("expected_"))),
                         ("complete", "bram_9e", [f"expected_bram_9e_{k}.json" for k in range(3)]))
        self.assertEqual((C.stands(E, at / "9e", self.look(at, E), self.KNOWN, FREE), C.stands(E, at / "9e", self.look(at, E), self.KNOWN, lambda p: "not committed")), ("", "not committed"))
        self.assertEqual(len({r["die"] for s in C.ORDER for r in self.look(at, s)["runs"]}), 1)
        again = self.copy()                                             # an output that moves where nothing of it was read, in the first part: said, and no halt
        a = self.drive(again, E, per_run={"run00": {"fault": "hmoved@3"}})
        c = a["closing"]
        self.assertEqual((a["state"], c["problems"], [bool(p["moved_with_no_cell_in_a_frame_read_or_after"]) for p in c["parts"]], list(c["said_beforehand_and_whether_it_held"].values())),
                         ("complete", [], [True, False, False], [False, False, False]))

    def test_step_9e_is_made_over_all_six(self) -> None:
        at = self.copy(9)                                               # the sweep and step 10 have not been made
        a = self.drive(at, E)
        self.assertEqual((a["state"], a["runs"], a["why"], (at / "9e" / "run00").exists()), ("waits", [], ["step 9s is not complete when its stored runs are taken again"], False))
        at = self.copy()
        a = self.drive(at, E, max_new=1)
        self.assertEqual((a["state"], len(a["runs"]), a["next_set"], a["runs"][0]["decision"]), ("go on", 1, "bram_9e_1", "go on"))
        (at / "10" / "bit_5.json").write_text("{}\n")                    # the product of step 10 is not what its runs give: no further run of step 9e
        _, why = C.up_to(E, self.dirs(at), self.KNOWN, FREE)
        self.assertEqual(why, "bit_5.json of step 10 is not what its stored runs give when they are taken again")
        a = self.drive(at, E)
        self.assertEqual((a["state"], len(a["runs"]), a["held"]), ("go on", 1, f"no run of step 9e: {why}"))

    def test_what_is_said_of_a_read_that_goes_on_into_the_next_frame(self) -> None:
        """The closing of BRAM.9e over runs as a device might give them: where the guess holds and where it does not.
        The frame after a read is the one the census has next — on the made-up device a column is seven frames and
        the next begins at another address; halves 0 and 1 have their cells in the column that begins at 0x100 of a
        row, halves 2 and 3 in the next."""
        table, row = M.table_of(), M.ROWS[0][1]
        every = [int(e["far"], 16) for e in self.KNOWN["census"]["entries"]]
        content = st.words_of(M.design(), "w3")
        word = content[1 * M.WORDS + 2]                                 # the word of address 2 of half 1, and the frames its cells lie in
        cells = {M.at(1 << 15 | 2 << 5 | bit)[0] for bit in range(M.WIDTH)}
        self.assertEqual(([a for a in range(M.WORDS) if content[M.WORDS + a] == word], cells <= {row + 0x100 + f for f in range(6)}, [a for a in range(M.WORDS) if content[a] == word]),
                         ([2], True, []))
        shown = {"entry": 0, "counter": "0x00000028", "half": 1, "port_a": True, "port_b": False, "shown_a": f"{word:#07x}", "shown_b": "0x00000", "more": 1}
        by_b = {"entry": 1, "counter": "0x00000030", "half": 1, "port_a": False, "port_b": True, "shown_a": f"{word:#07x}", "shown_b": "0x00001"}

        def closed(reads, a, b=()):
            run = {"dir": "run00", "part": "a part", "_reads": reads, "first": "f", "last": "l",
                   "memory": {"states": [{"counter": ["0x00000010", "0x00000030"],
                                          "outputs": {"events": len(a) + len(b), "logged": 2, "moved_a": list(a), "moved_b": list(b), "log": [shown, by_b]}}]}}
            c = C.close_9e([run], table, self.KNOWN)
            (p,), (said,) = c["parts"], c["said_beforehand_and_whether_it_held"].items()
            self.assertEqual((said[0], c["problems"], "_holds" in p), (f"a part: {self.GUESS}", [], False))
            return (said[1], p["halves_with_a_cell_in_a_frame_read"], p["halves_with_a_cell_in_a_frame_after_and_in_none_read"], p["moved_with_no_cell_in_a_frame_read_or_after"],
                    p["port_a_did_not_move"]["with_a_cell_in_a_frame_read"], p["port_a_did_not_move"]["with_a_cell_in_a_frame_after"],
                    [int(f, 16) - row for f in p["frames_after_the_last_frame_of_a_read_that_were_not_read"]]), p

        before = [(row + 0x86, 1)]                                      # the last frame of a column without memories; the next column has those of halves 0 and 1
        lies = set()
        for reads, a, b, want in (
                (before, [0, 1], [1], (True, [], [0, 1], [], [], [], [0x100])),          # their outputs moved, and no other: as the guess says
                (before, [0, 1], [], (True, [], [0, 1], [], [], [], [0x100])),           # port B's need not
                (before, [], [], (False, [], [0, 1], [], [], [0, 1], [0x100])),          # none moved
                (before, [1], [], (False, [], [0, 1], [], [], [0], [0x100])),            # one of the two
                (before, [0, 1, 2], [], (False, [], [0, 1], [2], [], [], [0x100])),      # and one of a column further on
                (before, [0, 1], [2], (False, [], [0, 1], [2], [], [], [0x100])),        # port B's alone, of a column further on
                (before, [0], [1], (False, [], [0, 1], [], [], [1], [0x100])),           # port B's where port A's did not
                ([(row + 0x84, 3)], [0, 1], [], (True, [], [0, 1], [], [], [], [0x100])),               # the frame after the last frame of a read, not after its first
                ([(row + 0x106, 1)], [2, 3], [], (True, [], [2, 3], [], [], [], [0x180])),              # the frame the census has next, which is not the address one more
                ([(row + 0x80, 3)], [], [], (True, [], [], [], [], [], [0x83])),                        # a read inside a column without memories
                ([(row + 0x100, 3), (row + 0x103, 2)], [0, 1], [], (True, [0, 1], [], [], [], [], [0x105])),   # a frame after that has cells of halves already read: theirs once
                ([(row + 0x100, 3), (row + 0x103, 3)], [0, 1], [0], (True, [0, 1], [], [], [], [], [0x106])),  # a frame that was read is no frame after
                ([(row + 0x100, 3), (row + 0x103, 3)], [1], [], (False, [0, 1], [], [], [0], [], [0x106])),
                ([(row + 0x100, 3), (row + 0x103, 3), (row + 0x106, 1)], [0, 1, 2, 3], [], (True, [0, 1], [2, 3], [], [], [], [0x180])),
                ([(row + 0x100, 3), (row + 0x103, 3), (row + 0x106, 1)], [0, 1], [], (False, [0, 1], [2, 3], [], [], [2, 3], [0x180]))):
            got, p = closed(reads, a, b)
            self.assertEqual(got, want, (reads, a, b))
            e, other = p["log"]                                         # of the word port A showed: where it is in its memory, and whether its cells lie in a frame read or after
            read = {far + j for far, n in reads for j in range(n)}
            self.assertEqual((e["addresses_of_the_half_that_hold_what_port_a_showed"], e["the_first"], e["a_cell_of_theirs_lies_in_a_frame_read"], e["a_cell_of_theirs_lies_in_a_frame_after"]),
                             (1, [2], bool(cells & read), bool(cells & {row + x for x in want[6]})), reads)
            lies.add((e["a_cell_of_theirs_lies_in_a_frame_read"], e["a_cell_of_theirs_lies_in_a_frame_after"]))
            self.assertEqual(other, dict(by_b, of_the_time_between_the_counter_s_two_readings=1.0), "of what port B showed nothing more is asked")
        self.assertTrue({(False, True), (True, False), (False, False)} <= lies, lies)
        self.assertEqual((p["run"], p["part"], p["reads"], p["frames"], p["first"], p["last"], p["events"], p["logged"], p["halves_whose_output_moved"]),
                         ("run00", "a part", 3, 7, "f", "l", 2, 2, {"A": [0, 1], "B": []}))
        self.assertEqual(p["log"][0], {"entry": 0, "counter": "0x00000028", "half": 1, "port_a": True, "port_b": False, "shown_a": f"{word:#07x}", "shown_b": "0x00000",
                                       "of_the_time_between_the_counter_s_two_readings": 0.75, "addresses_of_the_half_that_hold_what_port_a_showed": 1, "the_first": [2],
                                       "a_cell_of_theirs_lies_in_a_frame_read": True, "a_cell_of_theirs_lies_in_a_frame_after": False})
        got, p = closed([(every[-1], 1)], [], [])                       # the census has no address after its last: nothing is said to follow it
        self.assertEqual((got[0], got[6], p["frames_after_the_last_frame_of_a_read_that_were_not_read"]), (True, [], []))
        two = C.close_9e([dict(r, dir=d, part=n) for d, n, r in (("run00", "one", {"_reads": before, "first": "", "last": "", "memory": {"states": [{"counter": ["0x0", "0x8"], "outputs":
                          {"events": 0, "logged": 0, "moved_a": [], "moved_b": [], "log": []}}]}}), ("run01", "other", {"_reads": [(row + 0x80, 3)], "first": "", "last": "", "memory":
                          {"states": [{"counter": ["0x0", "0x8"], "outputs": {"events": 0, "logged": 0, "moved_a": [], "moved_b": [], "log": []}}]}}))], table, self.KNOWN)
        self.assertEqual((list(two["said_beforehand_and_whether_it_held"].values()), two["outcome"]),
                         ([False, True], "one: 0 output(s) of port A moved and 0 of port B; other: 0 output(s) of port A moved and 0 of port B"))

    def test_bit_5_not_as_the_map_says_is_a_result(self) -> None:
        at = self.copy(S)
        a = self.drive(at, 10, checked=False)                           # a device without the check: the bit shows after no read
        c = a["closing"]
        self.assertEqual((a["state"], c["problems"], c["the_map_holds_on_this_side"]), ("complete", [], False))
        self.assertEqual({n: (s["bit_5_shown_after"], s["the_map_says_it_shows_after"], s["reads_not_as_the_map_says"], s["as_the_map_says"]) for n, s in c["states"].items()},
                         {"q": (0, 0, 0, True), "q, a cell more": (0, 3, 3, False), "zero": (0, 12, 12, False)})
        self.assertEqual(len(c["states"]["zero"]["the_first"]), 12)
        self.assertIn("zero: bit 5 after 0 of 12 reads, 12 not as the map says", c["outcome"])
        wrote = json.loads((at / "10" / "bit_5.json").read_text())
        self.assertEqual((wrote["schema"], wrote["the_map_holds_on_this_side"], wrote["bit_5_shown_after_reads"]), ("bram_10_bit_5", False, {"q": 0, "q, a cell more": 0, "zero": 0}))
        at = self.copy(S)
        c = self.drive(at, 10, fault="bit5@2")["closing"]               # and one read of `q` after which it shows
        self.assertEqual((c["states"]["q"]["bit_5_shown_after"], c["states"]["q"]["reads_not_as_the_map_says"], c["states"]["q"]["the_first"][0]["shown"], c["the_map_holds_on_this_side"]),
                         (1, 1, True, False))

    def test_what_the_chains_write(self) -> None:
        at = self.made()
        d = M.design()
        cand = json.loads((at / "6" / "candidates.json").read_text())
        self.assertEqual((cand["schema"], cand["label"], cand["design"], cand["candidates"], len(cand["frames_with_candidates"]), len(cand["places"])),
                         ("bram_6_candidates", "half-open", "bram_b", 1728, 36, 36))
        self.assertEqual(D.count(D.found_from(cand["places"])), (1728, 0))
        self.assertEqual([r["set"] for r in cand["runs"]], ["bram_6_0", "bram_6_1", "bram_6_2"])
        self.assertEqual({k: v for k, v in cand["held_to_the_table_of_bram_a"].items() if k != "first"},
                         {"candidates": 1728, "places": 1728, "both": 1728, "candidates_that_are_no_place": 0, "places_that_are_no_candidate": 0,
                          "inverted_in_one_and_not_the_other": 0, "the_same": True})
        self.assertEqual(list(cand)[:10], ["schema", "schema_version", "label", "design", "runs", "outcome", "the_reads_left_the_memories_alone", "an_output_moved",
                                           "halves_whose_output_moved", "bit_5_shown_after_reads"])
        self.assertEqual(cand["halves_whose_output_moved"]["zero"], {"A": [], "B": []})
        table = json.loads((at / "7" / "table.json").read_text())
        raw = (at / "7" / "table.bin").read_bytes()
        self.assertEqual((table["schema"], table["table"], table["words"], table["width"], len(table["halves"]), table["width_of_port_b"]),
                         ("bramb_map", {"file": "table.bin", "bytes": 4 * 1728, "sha256": hashlib.sha256(raw).hexdigest()}, M.WORDS, M.WIDTH, M.HALVES, [1, 2, 4, 9] * 3))
        self.assertEqual(D.table_from([int(f, 16) for f in table["frames"]], raw, 1728), M.table_of())
        self.assertEqual(table["halves"], [h["name"] for h in d["ram"]["halves"]])
        conf = json.loads((at / "8" / "confirmed.json").read_text())
        self.assertEqual((conf["schema"], conf["confirmed"]["holds"], conf["as_loaded"]["holds"], conf["the_two_designs_on_one_another"]["one_rule_for_every_site"]),
                         ("bram_8_confirmed", True, True, True))
        outs = json.loads((at / "9" / "outputs.json").read_text())
        self.assertEqual((outs["schema"], [p["part"] for p in outs["parts"]], [r["set"] for r in outs["runs"]]),
                         ("bram_9_outputs", list(st.PART_NAMES), ["bram_9_0", "bram_9_1", "bram_9_2"]))
        used = json.loads((at / "9s" / "in_use.json").read_text())
        self.assertEqual((used["schema"], used["the_reads_left_the_memories_alone"], used["words_the_design_found_unlike"]), ("bram_9s_in_use", None, 0))
        bit = json.loads((at / "10" / "bit_5.json").read_text())
        self.assertEqual((bit["schema"], bit["the_map_holds_on_this_side"], bit["bit_5_shown_after_reads"]), ("bram_10_bit_5", True, {"q": 0, "q, a cell more": 3, "zero": 12}))
        for step in SIX:
            root = self.dirs(at)[step]
            chain = json.loads((root / "chain.json").read_text())
            self.assertEqual((chain["state"], chain["step"]), ("complete", f"bram_{st.NAME[step]}"))
            self.assertFalse([k for k in chain["closing"] if k.startswith("_")] + [k for r in chain["runs"] for k in r if k.startswith("_")])
            self.assertEqual(sorted(p.name for p in root.iterdir() if p.is_file() and p.name.startswith("expected_")),
                             sorted(f"expected_{n}.json" for n, (s, _) in st.SETS.items() if s == step and n in [r["set"] for r in chain["runs"]]))
            self.assertEqual(C.stands(step, root, self.look(at, step), self.KNOWN, FREE), "")
            self.assertEqual(C.stands(step, root, self.look(at, step), self.KNOWN, lambda p: "not committed"), "not committed")
        self.assertEqual(C.PRODUCT, {6: "candidates.json", 7: "table.json", 8: "confirmed.json", 9: "outputs.json", S: "in_use.json", 10: "bit_5.json", E: "last_read.json"})

    def test_the_runs_of_the_device_itself(self) -> None:
        import s2_2_shares
        k = dict(json.loads(st.DESIGN.read_text()), census=json.loads(s2_2_shares.CENSUS.read_text()))
        self.assertEqual((C.runs_of(6, k), C.runs_of(8, k)), (["bram_6_0", "bram_6_1", "bram_6_2"], ["bram_8_0", "bram_8_1", "bram_8_2"]))
        for step in (7, 9, S, 10, E):
            with self.assertRaises(ValueError):
                C.runs_of(step, k)
        where = {"frames_with_candidates": [e["far"] for e in k["census"]["entries"] if e["block_type"] == 1 and e["column"] >= 2]}
        self.assertEqual((len(C.runs_of(7, dict(k, candidates=where))), C.runs_of(9, dict(k, candidates=where)), C.runs_of(S, dict(k, candidates=where))),
                         (12, ["bram_9_0", "bram_9_1", "bram_9_2"], ["bram_9s_0"]))
        self.assertEqual((C.cells_of(k), len(C.addresses(k))), (2211840, 1280))
        self.assertEqual((set(C.built_sets(7)), set(C.built_sets(S)), set(C.built_sets(9))), ({f"bram_7_{i:02d}" for i in range(12)}, {"bram_9s_0"}, {f"bram_9_{i}" for i in range(3)}))
        self.assertEqual((C.runs_of(E, dict(k, candidates=where)), set(C.built_sets(E))), (["bram_9e_0", "bram_9e_1", "bram_9e_2"], {f"bram_9e_{i}" for i in range(3)}))
        self.assertEqual({st.NAME[s]: p.relative_to(ROOT).as_posix() for s, p in C.DIRS.items()},
                         {"6": "evidence/bram_6_17A6", "7": "evidence/bram_7_17A6", "8": "evidence/bram_8_17A6", "9": "evidence/bram_9_17A6", "9s": "evidence/bram_9s_17A6",
                          "10": "evidence/bram_10_17A6", "9e": "evidence/bram_9e_17A6"})
        self.assertEqual((C.ORDER, C.STEP_ARG, C.IN_USE, C.TABLE_OF_BRAM_A.relative_to(ROOT).as_posix()),
                         ((6, 7, 8, 9, 91, 10, 92), {"6": 6, "7": 7, "8": 8, "9": 9, "9s": 91, "10": 10, "9e": 92}, "w3, in use", "evidence/bram_2_17A6"))
        self.assertEqual((C.EDGE, SIX), (92, (6, 7, 8, 9, 91, 10)))

    def test_the_table_of_bram_a_is_the_committed_one(self) -> None:
        a = C.table_of_bram_a(committed=FREE)
        self.assertEqual((a["design"]["name"], len(a["table"]), a["sha256"][:12], sum(1 for p in a["table"] if p == D.NO_PLACE)), ("bram_a", 2211840, "905f6f8cbaa6", 0))
        with self.assertRaises(ValueError) as e:
            C.table_of_bram_a(committed=lambda p: f"{p.name} has a file that is not in the commit")
        self.assertEqual(str(e.exception), "the table of BRAM.2 is not in git as it stands: bram_2_17A6 has a file that is not in the commit")
        tmp = Path(scratch_dirs.mkdtemp(prefix="smtablea_"))
        shutil.copy(C.TABLE_OF_BRAM_A / "table.json", tmp)
        raw = (C.TABLE_OF_BRAM_A / "table.bin").read_bytes()
        (tmp / "table.bin").write_bytes(raw[:100] + bytes([raw[100] ^ 1]) + raw[101:])
        with self.assertRaises(ValueError) as e:
            C.table_of_bram_a(tmp, committed=FREE)
        self.assertEqual(str(e.exception), "the table of BRAM.2 is not the file its description names")
        with self.assertRaisesRegex(ValueError, "the table of BRAM.2 is not the file its description names"):
            C.table_of_bram_a(tmp)                                      # asked of git or not

    # ------------------------------------------------------------------------------------------ what stands between the runs
    def test_no_second_run_before_the_first_is_committed(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))
        a = self.drive(at, 6, committed=lambda p: f"{p.name} is not committed whole")
        self.assertEqual((a["state"], len(a["runs"]), a.get("blocked")), ("go on", 1, None))
        self.assertEqual(a["held"], "no second run before the first is committed: run00 is not committed whole")
        self.assertFalse((at / "6" / "run01").exists())
        self.assertFalse((at / "6" / "candidates.json").exists())
        b = self.drive(at, 6, max_new=1)
        self.assertEqual((b["state"], len(b["runs"])), ("go on", 2))
        self.assertEqual(self.drive(at, 6)["state"], "complete")

    def test_no_run_of_a_step_before_the_one_before_it_stands(self) -> None:
        at = self.copy(6)
        seen = []
        a = self.drive(at, 7, committed=lambda p: seen.append(p.name) or f"{p.name} is not committed whole")
        self.assertEqual((a["state"], len(a["runs"]), seen), ("go on", 0, ["6"]))
        self.assertEqual(a["held"], "no run of step 7: 6 is not committed whole")
        self.assertFalse((at / "7" / "run00").exists())
        for step in (8, 9, S, 10):
            self.assertEqual((self.look(at, step)["state"], self.look(at, step)["why"]), ("waits", ["step 7 is not complete when its stored runs are taken again"]), step)
        (at / "6" / "candidates.json").write_text((at / "6" / "candidates.json").read_text().replace('"candidates": 1728', '"candidates": 1729'))
        a = self.drive(at, 7)
        self.assertEqual(a["held"], "no run of step 7: candidates.json of step 6 is not what its stored runs give when they are taken again")
        (at / "6" / "candidates.json").unlink()
        self.assertIn("is not there as a file that can be read", self.drive(at, 7)["held"])

    def test_the_table_stands_only_with_its_places(self) -> None:
        at = self.copy(7)
        raw = (at / "7" / "table.bin").read_bytes()
        (at / "7" / "table.bin").write_bytes(raw[:8] + bytes([raw[8] ^ 2]) + raw[9:])
        a = self.drive(at, 8)
        self.assertEqual((len(a["runs"]), a["held"]), (0, "no run of step 8: table.bin of step 7 is not what its stored runs give when they are taken again"))
        (at / "7" / "table.bin").unlink()
        self.assertIn("table.bin of step 7 is not there", self.drive(at, 8)["held"])

    def test_the_words_of_step_10_are_made_again_and_committed_before_its_first_run(self) -> None:
        at = self.copy(S)
        a = self.drive(at, 10, words=False)
        self.assertEqual((a["state"], a["why"], len(a["runs"])), ("waits", ["the words of the step are not written (q.json: host/bramb_q.py --write)"], 0))
        self.assertFalse((at / "10" / "run00").exists())
        before, _ = C.up_to(10, self.dirs(at), self.KNOWN, FREE)
        made = self.words(before, self.KNOWN)
        (at / "10").mkdir(exist_ok=True)
        other = json.loads(json.dumps(made)); other["q"][0][2] ^= 1
        (at / "10" / "q.json").write_text(json.dumps(other))
        a = self.drive(at, 10)
        self.assertEqual((a["state"], a["why"]), ("halted", ["q.json is not what the stored runs of steps 6 and 7 give when its words are made again"]))
        said = json.loads(json.dumps(made)); said["predicted"]["q"]["shows_after"].append("0x00800100")     # the words as they are, and something else said of them
        (at / "10" / "q.json").write_text(json.dumps(said))
        self.assertEqual(self.drive(at, 10)["state"], "halted")
        (at / "10" / "q.json").write_text(json.dumps(made, indent=1) + "\n")
        seen = []
        a = self.drive(at, 10, committed=lambda p: "" if p.parent.name != "10" else (seen.append(p.name) or "q.json is not in the commit"))
        self.assertEqual((a["state"], len(a["runs"]), a["held"], seen), ("go on", 0, "no run before the words and what is said of them are committed: q.json is not in the commit", ["q.json"]),
                         "the one file is asked of git, not the directory the chain writes its own state in")
        self.assertFalse((at / "10" / "run00").exists())
        self.assertEqual(self.drive(at, 10)["state"], "complete")
        (at / "10" / "run00" / "x").write_text("")                      # a run with something beside it that the chain did not put there is still that run
        self.assertEqual(self.look(at, 10)["state"], "complete")
        (at / "10" / "q.json").write_text(json.dumps(other))             # the words changed after the run: nothing of it stands
        self.assertEqual(self.look(at, 10)["state"], "halted")

    def test_reads_the_map_says_nothing_of_are_told_beside_the_outcome_of_step_10(self) -> None:
        """"As the map says" is of the reads it says something of; where it says nothing of some, the outcome names
        how many (review of 2804bf3). The made-up check says of every frame, so the words are made here with one
        read moved to those it does not say of — in the file and where the chain makes them again."""
        at = self.copy(S)
        real = C.words_for

        def words_for(*a) -> dict:
            q = json.loads(json.dumps(real(*a)))
            said = q["predicted"]["zero"]
            said["the_map_does_not_say"] = [said["shows_after"].pop(0)]
            return q
        with mock.patch.object(C, "words_for", words_for):
            a = self.drive(at, 10)
        self.assertEqual((a["state"], a["closing"]["problems"]), ("complete", []))
        zero = a["closing"]["states"]["zero"]
        self.assertEqual((zero["reads"], zero["bit_5_shown_after"], zero["the_map_says_it_shows_after"], zero["reads_the_map_does_not_say_of"], zero["reads_not_as_the_map_says"], zero["as_the_map_says"]),
                         (12, 12, 11, 1, 0, True))
        self.assertEqual(a["closing"]["outcome"], "q: bit 5 after 0 of 12 reads, as the map says; q, a cell more: bit 5 after 3 of 12 reads, as the map says; "
                                                  "zero: bit 5 after 12 of 12 reads, as the map says (of 1 of them it says nothing)")

    @staticmethod
    def git(at: Path, *args: str) -> str:
        r = subprocess.run(["git", "-C", str(at), "-c", "user.name=a test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", *args], capture_output=True, text=True)
        if r.returncode:
            raise AssertionError(f"git {' '.join(args)}: {r.stderr}")
        return r.stdout

    def test_step_10_goes_on_in_a_repository_once_its_words_are_committed(self) -> None:
        """With git itself and no stand-in for it (review of 2804bf3): the chain writes chain.json into the directory
        of the step before it asks, so a chain that asked git of the whole directory was held at every start,
        whatever was committed. It asks of q.json alone."""
        at = self.copy(S)
        before, _ = C.up_to(10, self.dirs(at), self.KNOWN, FREE)
        q = at / "10" / "q.json"
        q.parent.mkdir(exist_ok=True)
        q.write_text(json.dumps(self.words(before, self.KNOWN), indent=1) + "\n")
        self.assertEqual(C.committed(q), "q.json is not in a git repository")
        self.git(at, "init", "-q")
        self.git(at, "add", "-A", "--", *(st.NAME[s] for s in SIX[:-1]))
        self.git(at, "commit", "-q", "-m", "the steps before, without the words")
        for _ in range(2):                                              # held, and held the same when it is asked again
            a = self.drive(at, 10, committed=C.committed)
            self.assertEqual((a["state"], len(a["runs"]), a["held"]),
                             ("go on", 0, "no run before the words and what is said of them are committed: q.json is not in the last commit as a plain file"))
        self.assertTrue((at / "10" / "chain.json").is_file() and not (at / "10" / "run00").exists())
        self.git(at, "add", "--", "10/q.json")
        self.git(at, "commit", "-q", "-m", "the words")
        self.assertIn("chain.json", C.committed(at / "10"), "the directory is not committed whole: the chain's own state is in it")
        a = self.drive(at, 10, committed=C.committed)
        self.assertEqual((a["state"], len(a["runs"]), a.get("held")), ("complete", 1, None))

    def test_one_file_as_it_is_in_the_last_commit(self) -> None:
        at = Path(scratch_dirs.mkdtemp(prefix="smgitbramb_"))
        f, other = at / "d" / "f.json", at / "d" / "other.json"
        f.parent.mkdir()
        f.write_text("{}\n"); other.write_text("{}\n")
        self.assertEqual((C.file_committed(f), C.file_committed(at / "d" / "none.json"), C.committed(at / "d" / "none.json")),
                         ("f.json is not in a git repository", "none.json is not there as a plain file", "none.json is not there as a directory"))
        self.git(at, "init", "-q")
        self.assertEqual(C.file_committed(f), "f.json is not in the last commit as a plain file", "a repository without a commit")
        self.git(at, "add", "--", "d/f.json"); self.git(at, "commit", "-q", "-m", "one")
        self.assertEqual((C.file_committed(f), C.committed(f), C.file_committed(other)), ("", "", "other.json is not in the last commit as a plain file"))
        self.assertIn("other.json", C.committed(f.parent), "and a directory is held whole, as before")
        f.write_text("{} \n")
        self.assertEqual(C.file_committed(f), "f.json is not in the last commit as it stands")
        self.git(at, "add", "--", "d/f.json")                           # what the index holds is not asked: the last commit is
        self.assertEqual(C.file_committed(f), "f.json is not in the last commit as it stands")
        f.unlink(); f.symlink_to("other.json")                          # a link to a file with the bytes of the commit
        self.assertEqual((other.read_text(), C.file_committed(f), C.committed(f)), ("{}\n", "f.json is not there as a plain file", "f.json is not there as a plain file"))
        link = at / "d" / "l.json"                                      # in the commit as a link; here a plain file whose bytes hash as the link does
        link.symlink_to("other.json")
        self.git(at, "add", "--", "d/l.json"); self.git(at, "commit", "-q", "-m", "a link")
        link.unlink(); link.write_text("other.json")
        self.assertEqual(self.git(at, "hash-object", "--no-filters", "--", "d/l.json").strip(), self.git(at, "ls-tree", "HEAD", "--", "d/l.json").split()[2])
        self.assertEqual(C.file_committed(link), "l.json is not in the last commit as a plain file")
        self.git(at, "config", "core.autocrlf", "input")                # the bytes as they are, not as a filter of git would store them
        ends = at / "d" / "ends.json"
        ends.write_bytes(b"{}\r\n")
        self.git(at, "add", "--", "d/ends.json"); self.git(at, "commit", "-q", "-m", "line ends")
        self.assertEqual((ends.read_bytes(), self.git(at, "cat-file", "-p", "HEAD:d/ends.json")), (b"{}\r\n", "{}\n"))
        self.assertEqual(C.file_committed(ends), "ends.json is not in the last commit as it stands")

    def test_looking_asks_git_nothing_and_going_on_asks(self) -> None:
        """The steps stored whole where there is no repository — as they will be in the copies of the tree that the
        mutant tool and tests/suite_in_copies.py make, once they are stored. Looking says of each what its runs give
        (review of 2804bf3: it said of step 8 that step 7 was not complete, and counted none of its runs)."""
        at = self.copy()
        self.assertEqual(C.committed(at / "6"), "6 is not in a git repository")
        def no_board(root):
            raise AssertionError("a board was asked for")
        for step, n in zip(SIX, (3, 6, 3, 3, 1, 1)):
            out = io.StringIO()
            with mock.patch.dict(C.DIRS, self.dirs(at)), mock.patch.object(C, "known_of_the_device", lambda committed=None: self.KNOWN), mock.patch.object(C, "board_runner", no_board), \
                    mock.patch.object(sys, "argv", ["bramb_chain.py", st.NAME[step]]), contextlib.redirect_stdout(out):
                rc = C.main()
            self.assertEqual((rc, out.getvalue().strip().splitlines()[-1]), (0, f"{n} run(s) stored of {n}; the chain: complete"), st.NAME[step])
        for go, said in (((), (0, "0 run(s) stored of 3; the chain: go on")), (("--go",), (1, "HELD: no run of step 9e: 6 is not in a git repository"))):   # the seventh, of which nothing is stored
            out = io.StringIO()
            with mock.patch.dict(C.DIRS, self.dirs(at)), mock.patch.object(C, "known_of_the_device", lambda committed=None: self.KNOWN), mock.patch.object(C, "board_runner", no_board), \
                    mock.patch.object(sys, "argv", ["bramb_chain.py", "9e", *go]), contextlib.redirect_stdout(out):
                rc = C.main()
            self.assertEqual((rc, out.getvalue().strip().splitlines()[-1], (at / "9e").exists()), (*said, False), go)
        out = io.StringIO()                                             # and no run is made over steps that git cannot be asked of
        with mock.patch.dict(C.DIRS, self.dirs(at)), mock.patch.object(C, "known_of_the_device", lambda committed=None: self.KNOWN), mock.patch.object(C, "board_runner", no_board), \
                mock.patch.object(sys, "argv", ["bramb_chain.py", "8", "--go"]), contextlib.redirect_stdout(out):
            rc = C.main()
        self.assertEqual((rc, out.getvalue().strip()), (1, "HELD: no run of step 8: 6 is not in a git repository"))

    def test_a_run_is_not_sent_where_the_run_script_would_refuse_it(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))
        a = self.drive(at, 6, refuses=lambda name, out: f"no {name} into {out.name}")
        self.assertEqual((a["held"], a["blocked"], len(a["runs"])), ("nothing was sent: no bram_6_0 into run00", True, 0))
        self.assertFalse((at / "6" / "run00").exists())

    # ------------------------------------------------------------------------------------------ what halts
    def test_a_memory_that_a_read_changed_halts_the_chain(self) -> None:
        M.prepared()
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))
        a = self.drive(at, 6, per_run={"run01": {"fault": "hdisturb@4"}})
        self.assertEqual((a["state"], len(a["runs"]), a["runs"][1]["decision"]), ("halted", 2, "halt"))
        self.assertTrue(any("it is an answer of the device" in w for w in a["why"]) or any("the run script's verdict is FAIL" in w for w in a["why"]), a["why"])
        self.assertFalse((at / "6" / "run02").exists(), "nothing is run after a halt")
        self.assertFalse((at / "6" / "candidates.json").exists())
        self.assertEqual(self.drive(at, 6)["state"], "halted", "and nothing is run again")
        self.assertEqual(self.look(at, 7)["state"], "waits")

    def test_candidates_that_are_not_the_places_of_bram_a_halt_step_6(self) -> None:
        n, m = 3 << 15 | 3 << 5 | 3, 9 << 15 | 1 << 5
        for shows, counts in ((M.places(moved={n: ELSEWHERE}), (1, 1, 0)), (M.places(without=(n,)), (0, 1, 0)), (M.places(inverted=(m,)), (0, 0, 1)),
                              (M.places() + [(*ELSEWHERE, 0, [n])], (1, 0, 0))):
            M.prepared()
            at = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))
            a = self.drive(at, 6, shows=shows)
            c = a["closing"]
            self.assertEqual((a["state"], len(a["runs"])), ("halted", 3), counts)
            self.assertEqual(c["outcome"], f"2: other places, or fewer: {counts[0]} candidate(s) are no place of the table of BRAM.2, {counts[1]} place(s) of it are no candidate, "
                                           f"{counts[2]} read inverted in one and not the other")
            self.assertEqual(a["why"], ["the candidates are not the places of the table of BRAM.2 — " + c["outcome"][3:]])
            self.assertFalse((at / "6" / "candidates.json").exists())
            self.assertEqual(self.look(at, 7)["state"], "waits")
        at = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))
        a = self.drive(at, 6, fault="masked")
        self.assertEqual((a["state"], a["closing"]["candidates"], a["why"][0]), ("halted", 0, "nothing follows the content of the memories"))

    def test_a_cell_spelled_by_none_or_by_two_halts_step_7(self) -> None:
        """The device shows a cell nowhere from step 7 on: its place, a candidate of step 6, reads zero under every
        digit and so spells cell 0, which has a place of its own."""
        n = 3 << 15 | 3 << 5 | 3
        at = self.copy(6)
        a = self.drive(at, 7, shows=M.places(without=(n,)))
        c = a["closing"]
        self.assertEqual((a["state"], len(a["runs"]), c["outcome"]), ("halted", 6, "4: not every cell has one place, or the table does not hold under the words beside it"))
        self.assertEqual((c["without"], c["without_first"], c["several"], c["several_first"][0]["cell"], c["cells_with_one_place"]), (1, [n], 1, 0, 1726))
        self.assertEqual(a["why"], [f"1 cell(s) are spelled by no candidate, the first [{n}]", "1 cell(s) are spelled by more than one candidate, the first 0"])
        self.assertFalse((at / "7" / "table.json").exists() or (at / "7" / "table.bin").exists())
        self.assertEqual(self.look(at, 8)["state"], "waits")

    def test_what_step_7_is_closed_over(self) -> None:
        at = self.made(7)
        six, seven = self.look(at, 6), self.look(at, 7)
        frames = C.together(seven["runs"])
        found = six["closing"]["_found"]
        self.assertEqual(C.close_7(frames, found, self.KNOWN)["problems"], [])
        n = 7 << 15 | 2 << 5 | 11
        far, w, b = M.at(n)
        wrong = dict(frames, w2={k: list(v) for k, v in frames["w2"].items()})
        wrong["w2"][far][w] ^= 1 << b
        c = C.close_7(wrong, found, self.KNOWN)
        self.assertEqual((c["problems"], c["outcome"][:2], c["held_to_the_words_beside_the_digits"]["w1"]["holds"]),
                         ([f"under w2 1 cell(s) do not read as the table says, 0 were not read, of 1728 with a place: [{n}]"], "4:", True))
        fewer = dict(frames, w1={k: v for k, v in frames["w1"].items() if k != far})
        self.assertIn("under w1 0 cell(s) do not read as the table says, 48 were not read", C.close_7(fewer, found, self.KNOWN)["problems"][0])
        first = M.ROWS[0][1] + (2 << 7)                                 # a candidate that reads one under every digit — one of the ten words: it spells the number of no cell
        with_more = dict(found); with_more[first] = (found[first][0] | 1 << (32 * 4 + 17), found[first][1])
        c = C.close_7(frames, with_more, self.KNOWN)
        self.assertEqual((c["spelled_no_cell"], c["problems"][0][:42], c["held_to_the_words_beside_the_digits"]), (1, "1 candidate(s) spell the number of no cell", {}))
        without_a_digit = {k: v for k, v in frames.items() if k != "d7"}
        with self.assertRaises(ValueError):
            C.close_7(without_a_digit, found, self.KNOWN)

    def test_a_contradiction_to_the_table_halts_step_8(self) -> None:
        n = 5 << 15 | 3 << 5 | 9
        at = self.copy(7)
        a = self.drive(at, 8, shows=M.places(inverted=(n,)))
        self.assertEqual((a["state"], len(a["runs"]), a["closing"]["outcome"]), ("halted", 3, "a contradiction to the table"))
        self.assertEqual(a["why"], [f"under w19 1 cell(s) do not read as the table says, 0 were not read, of 1728 with a place: [{n}]"])
        self.assertEqual((a["closing"]["confirmed"]["holds"], a["closing"]["as_loaded"]["holds"]), (False, True))
        self.assertFalse((at / "8" / "confirmed.json").exists())
        self.assertEqual(self.look(at, 9)["state"], "waits")
        eight, six, seven = self.look(self.made(8), 8), self.look(self.made(8), 6), self.look(self.made(8), 7)
        frames = C.together(eight["runs"])
        far, w, b = M.at(n)
        loaded = {k: list(v) for k, v in six["closing"]["_as_loaded"].items()}
        loaded[far][w] ^= 1 << b
        c = C.close_8(frames, seven["closing"]["_table"], loaded, self.KNOWN)
        self.assertEqual(c["problems"], [f"as loaded 1 cell(s) do not read as the table says, 0 were not read, of 1728 with a place: [{n}]"])
        fewer = {"w19": {k: v for k, v in frames["w19"].items() if k != far}}
        c = C.close_8(fewer, seven["closing"]["_table"], six["closing"]["_as_loaded"], self.KNOWN)
        self.assertEqual(c["problems"][0], "69 addresses were read; block type 1 has 70 in the census")

    def test_a_cell_that_does_not_read_what_the_host_wrote_halts_step_10(self) -> None:
        at = self.copy(S)
        before, _ = C.up_to(10, self.dirs(at), self.KNOWN, FREE)
        half, address, word = self.words(before, self.KNOWN)["q"][0]
        n = half << 15 | address << 5 | (word & -word).bit_length() - 1   # a cell the host sets
        a = self.drive(at, 10, shows=M.places(inverted=(n,)))
        self.assertEqual((a["state"], len(a["runs"])), ("halted", 1))
        self.assertEqual(a["why"], [f"under {name} 1 cell(s) do not read in the frames what the host wrote, 0 were not read: [{n}]" for name in Q.STATES])
        self.assertFalse((at / "10" / "bit_5.json").exists())

    def test_runs_of_another_die_halt_the_chain(self) -> None:
        at = self.copy(6)
        a = self.drive(at, 7, per_run={"run02": {"dna": "123456789abcde"}})
        self.assertEqual((a["state"], len(a["runs"])), ("halted", 3))
        self.assertIn("run02: the runs do not name one die", a["why"][0])
        at = self.copy(6)
        a = self.drive(at, 7, dna="123456789abcde")                     # and a step whose every run is of another die than the step before it
        self.assertEqual((a["state"], len(a["runs"])), ("halted", 1))
        self.assertIn("run00: the runs do not name one die", a["why"][0])

    def test_ctl0_as_the_runs_of_s2_2_read_it(self) -> None:
        a = self.look(self.made(6), 6, dict(self.KNOWN, ctl0_in_s2_2="0x00000401"))
        self.assertEqual((a["state"], a["why"][0], len(a["runs"])), ("halted", "run00: CTL0 read 0x00000501 in this run and 0x00000401 in the runs of S2.2", 1))

    def test_a_stored_run_that_was_changed(self) -> None:
        def changed(change) -> dict:
            at = self.copy(6)
            change(at / "6")
            return self.look(at, 6)

        def result(d: Path) -> None:
            raw = (d / "run01" / "result.bin").read_bytes()
            (d / "run01" / "result.bin").write_bytes(raw[:4000] + bytes([raw[4000] ^ 1]) + raw[4001:])

        def verdict(d: Path) -> None:
            v = json.loads((d / "run00" / "verdict.json").read_text()); v["frames_read"] += 1
            (d / "run00" / "verdict.json").write_text(json.dumps(v))

        def record(d: Path) -> None:
            r = json.loads((d / "run02" / "run.json").read_text()); r["stage"] = "bram_6_1"
            (d / "run02" / "run.json").write_text(json.dumps(r))

        def a_set(d: Path) -> None:
            s = json.loads((d / "expected_bram_6_1.json").read_text()); s["params"][4] = "00000000"
            (d / "expected_bram_6_1.json").write_text(json.dumps(s))

        def gone(d: Path) -> None:
            shutil.rmtree(d / "run01")

        def more(d: Path) -> None:
            shutil.copytree(d / "run02", d / "run03")

        for change, said in ((result, "run01: the stored result is not the one whose checksum the board gave"),
                             (verdict, "run00: the verdict stored beside the result is not what the judge says of the stored result"),
                             (record, "run02: the run record is of stage bram_6_1, not bram_6_2"),
                             (a_set, "the set kept with the runs (expected_bram_6_1.json) is not the set the build writes now"),
                             (gone, "the run directories are not run00, run01, ... without a gap"),
                             (more, "4 run directories for 3 runs")):
            a = changed(change)
            self.assertEqual(a["state"], "halted", said)
            self.assertTrue(any(said in w for w in a["why"]), (said, a["why"]))

    def test_a_product_of_an_earlier_look_is_taken_away(self) -> None:
        at = self.copy(7)
        shutil.rmtree(at / "7" / "run05")
        said = []
        a = self.look(at, 7)
        self.assertEqual(a["state"], "go on")
        C.write_out(7, at / "7", a, self.KNOWN, said.append)
        self.assertEqual(said, ["table.json taken away: the chain is not complete as it is stored now", "table.bin taken away: the chain is not complete as it is stored now"])
        self.assertFalse((at / "7" / "table.json").exists() or (at / "7" / "table.bin").exists())
        self.assertEqual(self.look(at, 8)["state"], "waits")

    def test_more_runs_than_the_run_script_has_sets_for(self) -> None:
        few = dict(self.KNOWN, reads_a_run=3)                           # a list of three reads, one column: step 7 would be six lists of six runs
        with self.assertRaises(ValueError) as e:
            C.runs_of(7, dict(few, candidates=M.CANDIDATES))
        self.assertIn("the run script has sets for 12", str(e.exception))
        c = C.close_6(C.together(self.look(self.made(6), 6)["runs"]), few)   # and step 6 says so when it closes, before anything of step 7
        self.assertEqual(c["runs_of_step_7"], None)
        self.assertEqual(c["problems"], ["step 7 cannot be planned over the frames with candidates: BRAM.7 would be 36 runs; the run script has sets for 12"])
        fewer = {m: {k: v for k, v in f.items() if k != M.ROWS[0][1]} for m, f in C.together(self.look(self.made(6), 6)["runs"]).items()}
        self.assertEqual(C.close_6(fewer, self.KNOWN), {"problems": [f"under {m} 69 addresses were read; block type 1 has 70 in the census" for m in ("as loaded", "zero", "one")]})

    # ------------------------------------------------------------------------------------------ the program at the prompt
    def test_no_run_of_a_step_is_begun_where_the_step_before_does_not_stand(self) -> None:
        """Asked to go with nothing stored of the step before: held, in one line, and neither a board nor a file touched.
        Over directories of its own, not the stored ones — there a chain asked to go would go."""
        M.prepared()
        base = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))
        def no_board(root):
            raise AssertionError("a board was asked for")
        for step, said in (("7", "HELD: no run of step 7: step 6 is go on, not complete, when its stored runs are taken again"),
                           ("10", "HELD: no run of step 10: step 6 is go on, not complete, when its stored runs are taken again")):
            out = io.StringIO()
            with mock.patch.dict(C.DIRS, {s: base / f"step{st.NAME[s]}" for s in C.ORDER}), mock.patch.object(C, "board_runner", no_board), \
                    mock.patch.object(C, "known_of_the_device", lambda committed=None: self.KNOWN), mock.patch.object(sys, "argv", ["bramb_chain.py", step, "--go"]), contextlib.redirect_stdout(out):
                rc = C.main()
            self.assertEqual((rc, out.getvalue().strip().splitlines()[-1], sorted(base.rglob("*"))), (1, said, []))
        out = io.StringIO()
        with mock.patch.object(C, "board_runner", no_board), mock.patch.object(C, "known_of_the_device", no_board), \
                mock.patch.object(sys, "argv", ["bramb_chain.py", "10", "--go", "--dir", str(base / "elsewhere")]), contextlib.redirect_stdout(out):
            rc = C.main()
        self.assertEqual((rc, out.getvalue().strip()), (2, "REFUSED: the run script reads the words of step 10 where the step's own directory has them "
                                                          "(evidence/bram_10_17A6/q.json): no run into another"))
        self.assertEqual(C.arguments("bram_6_0", Path("x")), ["--stage", "bram_6_0", "--out", "x"])
        self.assertEqual(C.refusal("bram_6_0", Path(scratch_dirs.mkdtemp(prefix="smnowhere_")) / "run00"), "")

    def test_what_the_chains_know_of_the_device(self) -> None:
        with self.assertRaisesRegex(ValueError, "the table of BRAM.2 is not in git as it stands: bram_2_17A6 is not so"):
            C.known_of_the_device(lambda p: f"{p.name} is not so")
        k = C.known_of_the_device()                                     # looking asks git nothing of it
        self.assertEqual((k["name"], "bram_run" in k, k["ctl0_in_s2_2"], "census" in k, k["bram_a"]["design"]["name"], len(k["bram_a"]["table"]), k["check"].word, k["check"].bits),
                         ("bram_b", False, "0x00000501", True, "bram_a", 2211840, 50, 13))

    def test_sets_that_cannot_be_had_are_a_refusal_and_no_traceback(self) -> None:
        for what, error in (("built_sets", FileNotFoundError("no expected_bram_6_0.json")), ("known_of_the_device", ValueError("the table of BRAM.2 is not in git as it stands"))):
            said = io.StringIO()
            with mock.patch.object(C, what, side_effect=error), mock.patch.object(sys, "argv", ["bramb_chain.py", "6"]), contextlib.redirect_stdout(said):
                self.assertEqual(C.main(), 2, what)
            self.assertEqual(said.getvalue().strip(), f"REFUSED: the sets of the steps cannot be had: {error}")
        tmp = Path(scratch_dirs.mkdtemp(prefix="smchainbramb_"))         # and no run is sent over a table of BRAM.2 that is not in git as it stands
        def no_board(root):
            raise AssertionError("a board was asked for")
        said = io.StringIO()
        with mock.patch.object(C, "committed", lambda p: f"{p.name} has a file that is not in the commit"), mock.patch.object(C, "board_runner", no_board), \
                mock.patch.object(sys, "argv", ["bramb_chain.py", "6", "--go", "--dir", str(tmp)]), contextlib.redirect_stdout(said):
            self.assertEqual(C.main(), 2)
        self.assertEqual(said.getvalue().strip(), "REFUSED: the sets of the steps cannot be had: the table of BRAM.2 is not in git as it stands: bram_2_17A6 has a file that is not in the commit")
        self.assertEqual(list(tmp.iterdir()), [])

    def test_the_words_are_written_by_their_program_from_the_stored_steps(self) -> None:
        at = self.copy(S)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smq_"))
        before, _ = C.up_to(10, self.dirs(at), self.KNOWN, FREE)
        made = self.words(before, self.KNOWN)
        real = C.words_of_step_10
        asked = []
        with mock.patch.dict(C.DIRS, self.dirs(at)), mock.patch.object(C, "known_of_the_device", lambda committed=None: asked.append(committed) or self.KNOWN):
            self.assertEqual(json.loads(json.dumps(real(committed=FREE))), json.loads(json.dumps(made)))
            self.assertEqual(asked, [FREE], "the words rest on the table of BRAM.2 as it is in git")
            with mock.patch.object(C, "words_of_step_10", lambda: real(committed=FREE)):
                out = io.StringIO()
                with mock.patch.object(st, "Q", tmp / "x" / "q.json"), mock.patch.object(Q, "ROOT", tmp), contextlib.redirect_stdout(out):
                    self.assertEqual(Q.main(["bramb_q.py", "--write"]), 0)
                self.assertEqual(out.getvalue().strip(), "x/q.json: 42 words, 3 after them; 36 frames of 36")
                self.assertEqual((tmp / "x" / "q.json").read_text(), json.dumps(made, indent=1) + "\n")
                out = io.StringIO()
                with mock.patch.object(st, "Q", tmp / "y" / "q.json"), contextlib.redirect_stdout(out):
                    self.assertEqual(Q.main(["bramb_q.py"]), 0)
                self.assertEqual((out.getvalue(), (tmp / "y").exists()), (json.dumps(made, indent=1) + "\n", False), "without --write nothing is written")
            with mock.patch.object(C, "words_of_step_10", lambda: real(committed=lambda p: f"{p.name} is not committed whole")):     # the steps before are not committed
                out = io.StringIO()
                with mock.patch.object(st, "Q", tmp / "z" / "q.json"), contextlib.redirect_stdout(out):
                    self.assertEqual(Q.main(["bramb_q.py", "--write"]), 2)
                self.assertEqual((out.getvalue().strip(), (tmp / "z").exists()), ("REFUSED: no words of step 10: 6 is not committed whole", False))
            out = io.StringIO()                                         # and as the program is: what is in a scratch directory is in no commit
            with mock.patch.object(st, "Q", tmp / "z" / "q.json"), contextlib.redirect_stdout(out):
                self.assertEqual(Q.main(["bramb_q.py", "--write"]), 2)
            self.assertIn("REFUSED: no words of step 10: ", out.getvalue())

if __name__ == "__main__":
    unittest.main()
