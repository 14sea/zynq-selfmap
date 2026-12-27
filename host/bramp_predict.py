#!/usr/bin/env python3
"""BRAM.17 and BRAM.14, the write side made again: what is said beforehand, made again for the lists with the place of
each memory — docs/bram_plan.md, section 48, section 49 (point 6) and section 53.

    bramp_predict.py         print it (JSON); reads stored results and records only, touches no serial port

It can be made only when the product of the search made again, BRAM.18, is stored (host/bramr_chain.py; sections 60
to 62 — the search of BRAM.16 halted and found no place): the lists of the two steps are made from what that search
found (host/bramp_states.py), and so is this. For every run of the two steps, from the lists the run is given and from
nothing a run of these steps has shown:

    the writes     what host/bramw_predict.py says of the run of BRAM.11 that the run makes again — each write in its
                   order: at which frame, which bit it turns over, of which cell of which memory, and what the design
                   must then read — and beside each **the place of its memory**: which bit of the gap of the memory's
                   stretch, on which side, in which word of which frame of the stream; it is sent other than it reads
    bit 5          after which records of the run bit 5 of the status shows: by the map of the check bits, asked of
                   the frames the read side stored with the bits that then stand turned over — as before

Of the run on the second frame of a stream (BRAM.17, run 2) both answers are set down, and what is said is what was
said of it on 2026-12-25: that frame is not written.

**What is new in it against `evidence/bramw_prediction_2026-12-25` is the place and nothing else.** The cells, the
order of the writes, what the design reads after each and where bit 5 shows are worked out by the same functions
from the same stored frames; a test holds that they come out the same. Of what a place reads after a write nothing
is said here: the search showed it of one cell on each side, and the judge holds every frame a run reads after a
write to what the read side stored with the cells turned over, the place among its bits.

It decides nothing that the judge does not work out again from the same (host/bramp_judge.py); it is stored and
committed before the first run of BRAM.17, and the chain sends no run of BRAM.17 or BRAM.14 while what is stored is
not what this program gives. No database is read and nothing is graded."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramp_states as st  # noqa: E402
import bramw_judge  # noqa: E402
import bramw_predict  # noqa: E402
import check_word  # noqa: E402
import s2_2_shares  # noqa: E402

STORED = ROOT / "evidence" / "bramp_prediction" / "prediction.json"
STEPS = (st.THERE_AND_BACK, st.SAMPLE)
NOT_SAID = ("what a write's transfer leaves in the status; whether an output of a memory moves; anything of a frame a run does not read; what the place of a memory reads "
            "after a write, which the judge holds to what the read side stored")


def of_run(step: int, index: int, design: dict, census: dict, table, base: dict, check: check_word.Check, places: dict) -> dict:
    """What is said of one run. `base`: the frames the read side stored with the run's content; `places`: what the
    search found for each side."""
    if step not in STEPS:
        raise ValueError(f"nothing is said beforehand of a run of BRAM.{step} here")
    if base["content"] != st.CONTENT[step]:
        raise ValueError(f"the frames given were stored with the memories holding {base['content']}; the run has {st.CONTENT[step]}")
    p = st.plan_of(step, index, design, census, table, places=places)

    def writes(held: list) -> list[dict]:
        rows = bramw_predict.writes_of(p, held)
        for row, place in zip(rows, p["the_places"]):
            row["the_place_of_its_memory"] = {"side": place["side"], "bit_of_the_gap": place["number"], "word": place["word"], "bit": place["bit"],
                                              "in_the_second_frame_of_its_stream": place["in_the_second_frame_of_its_stream"], "sent": "other than it reads"}
        return rows
    out = {"set": st.set_name(step, index), "kind": p["kind"], "as_built_for": p["of_bram_11"], "content": p["content"], "states": [s["name"] for s in p["states"]],
           "records": p["records"], "writes": writes(p["held"]), "bit_5": bramw_predict.bit_5_of(p, check, base["frames"], False)}
    if p["second_frame"]:
        out["the_second_frame_of_a_stream"] = {"said": bramw_predict.SAID_OF_THE_SECOND_FRAME,
                                               "if_it_is_written": {"writes": writes(p["held_if_the_second_frame_is_written"]),
                                                                    "bit_5": bramw_predict.bit_5_of(p, check, base["frames"], True)}}
    return out


def predict(design: dict, census: dict, table, bases: dict, check_map: dict, rests_on: dict, places: dict, runs: list | None = None) -> dict:
    """Everything said beforehand. `bases`: content -> the stored frames; `runs`: (step, index) of each, all where none are named."""
    check = check_word.Check(check_map)
    places = {side: places[side] for side in st.SIDES}
    runs = [(s, k) for s in STEPS for k in range(st.RUNS[s])] if runs is None else runs
    return {"schema": "bramp_prediction", "schema_version": 1, "label": "half-open", "design": design.get("name"), "rests_on": rests_on, "the_search_found": places,
            "not_said": NOT_SAID, "runs": [of_run(s, k, design, census, table, bases[st.CONTENT[s]], check, places) for s, k in runs]}


def now() -> dict:
    """What this program gives today, from what is stored. Refused where the search is not stored, or found no place
    for a side."""
    places = st.stored_places(st.PLACES)
    design, census = json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    bases = {content: bramw_judge.stored_base(content) for content in sorted({st.CONTENT[s] for s in STEPS})}
    rests_on = {"table_sha256": hashlib.sha256(st.TABLE.read_bytes()).hexdigest(), "check_word_sha256": hashlib.sha256(check_word.MAP.read_bytes()).hexdigest(),
                "frames": {content: base["from"] for content, base in bases.items()}, "the_search_sha256": hashlib.sha256(st.PLACES.read_bytes()).hexdigest()}
    return predict(design, census, st.stored_table(design), bases, json.loads(check_word.MAP.read_text()), rests_on, places)


def main() -> int:
    try:
        said = now()
    except (OSError, ValueError) as e:
        print(f"REFUSED: nothing can be said from what is stored: {e}"); return 2
    print(json.dumps(said, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
