#!/usr/bin/env python3
"""BRAM.12 to BRAM.14, the write side of block RAM: what is said beforehand — docs/bram_plan.md, sections 39 and 41.

    bramw_predict.py         print it (JSON); reads stored results and records only, touches no serial port

For every run of the three steps, from the lists the run is given (host/bramw_states.py) and from nothing a run of
these steps has shown:

    the writes     each in its order: at which frame, which bit it turns over — none where a frame is sent back as it
                   was read —, of which cell of which memory, and what the design must then read: the cell's word
                   through port A and through port B, and how many words its check of every word of every memory
                   counts as unlike the content
    bit 5          after which records of the run bit 5 of the status shows: by the map of the check bits
                   (host/check_word.py), asked of the frames the read side stored with the bits that then stand
                   turned over. Of the record of a write's transfer and of the status read after it nothing is said

Of the run on the second frame of a stream (BRAM.13, run 2) both answers are set down. **Said: that frame is not
written**, as a write through this port left the second frame of its stream in block type 0 (S4.4e, docs/s4_plan.md,
section 69) — nothing measured says so of block type 1.

It rests on the table of BRAM.7 — which bit is which cell —, on the contents the design was built with, on the
frames BRAM.6 and BRAM.8 stored, and on the map of the check bits. It decides nothing that the judge does not work
out again from the same (host/bramw_judge.py); it is stored and committed before the first run of a step, and the
chain sends no run while what is stored is not what this program gives. No database is read and nothing is graded."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import bramw_judge  # noqa: E402
import bramw_states as st  # noqa: E402
import check_word  # noqa: E402
import s2_2_shares  # noqa: E402
import s4_1_states as st4  # noqa: E402
import s4_judge  # noqa: E402

STORED = ROOT / "evidence" / "bramw_prediction_2026-12-25" / "prediction.json"
SAID_OF_THE_SECOND_FRAME = "not written"                  # BRAM.13, run 2: as in block type 0
WORDS = {"a word": ("port_a", 0), "its parity bits": ("port_a", 1), "a word of port B": ("port_b", 0), "its parity bit": ("port_b", 1)}


def writes_of(p: dict, held: list) -> list[dict]:
    """The writes of a run in their order, each with what the design must read after it."""
    out = []
    for e, ((far, flip), (n, back)) in enumerate(zip(p["write_list"], p["schedule"])):
        cell = p["cells"][n] if p["cells"] else None
        then: dict = {}
        for h in held:
            if h is None or h["after_write"] != e:
                continue
            if h["what"] in WORDS and h.get("cell") == n:
                port, part = WORDS[h["what"]]
                then.setdefault(port, [None, None])[part] = f"{h['wanted']:#x}"
            elif h["what"] == "the words that differ from the content" and h.get("when") == "after a write":
                then["words_unlike_the_content"] = h["wanted"]
        row: dict = {"write": e, "frame": f"{far:#010x}", "turns_over": None, "cell": None, "turns_it": None, "then": then}
        if flip != st4.FLIP_NONE:
            word, bit = flip >> 8, flip & 0xFF
            row["turns_over"] = {"word": word % s4_judge.FRAME, "bit": bit, "in_the_second_frame_of_its_stream": word >= s4_judge.FRAME}
        if cell is not None:
            row["cell"] = {"name": cell["name"], "index": cell["index"], "bit_of_word": cell["bit_of_word"], "parity": cell["parity"], "holds": cell["loaded"],
                           "port_b_shows_it": cell["port_b"]["shows"]}
            row["turns_it"] = "back" if back else "over"
        out.append(row)
    return out


def bit_5_of(p: dict, check: check_word.Check, frames: dict, written: bool) -> dict:
    todo = s4_judge.schedule(p["entries"], p["reads"], 0, len(p["states"]))
    said = bramw_judge.said_of_bit_5(todo, p["write_list"], {w["address"]: w["next"] for w in p["write"]}, check, frames, written)
    return {"records_said_of": len(said), "shows_after_records": [i for i, says in sorted(said.items()) if says],
            "nothing_said_of_records": [i for i, says in sorted(said.items()) if says is None]}


def of_run(step: int, index: int, design: dict, census: dict, table, base: dict, check: check_word.Check) -> dict:
    """What is said of one run. `base`: the frames the read side stored with the run's content."""
    if base["content"] != st.CONTENT[step]:
        raise ValueError(f"the frames given were stored with the memories holding {base['content']}; the run has {st.CONTENT[step]}")
    p = st.plan_of(step, index, design, census, table)
    out = {"set": st.set_name(step, index), "kind": p["kind"], "content": p["content"], "states": [s["name"] for s in p["states"]], "records": p["records"],
           "writes": writes_of(p, p["held"]), "bit_5": bit_5_of(p, check, base["frames"], False)}
    if p["second_frame"]:
        out["the_second_frame_of_a_stream"] = {"said": SAID_OF_THE_SECOND_FRAME,
                                               "if_it_is_written": {"writes": writes_of(p, p["held_if_the_second_frame_is_written"]), "bit_5": bit_5_of(p, check, base["frames"], True)}}
    return out


def predict(design: dict, census: dict, table, bases: dict, check_map: dict, rests_on: dict, runs: list | None = None) -> dict:
    """Everything said beforehand. `bases`: content -> the stored frames; `runs`: (step, index) of each, all where none are named."""
    check = check_word.Check(check_map)
    runs = [(s, k) for s in st.STEPS for k in range(st.RUNS[s])] if runs is None else runs
    return {"schema": "bramw_prediction", "schema_version": 1, "label": "half-open", "design": design.get("name"), "rests_on": rests_on,
            "not_said": "what a write's transfer leaves in the status; whether an output of a memory moves; anything of a frame a run does not read",
            "runs": [of_run(s, k, design, census, table, bases[st.CONTENT[s]], check) for s, k in runs]}


def now() -> dict:
    """What this program gives today, from what is stored."""
    design, census = json.loads(st.DESIGN.read_text()), json.loads(s2_2_shares.CENSUS.read_text())
    bases = {content: bramw_judge.stored_base(content) for content in sorted(set(st.CONTENT.values()))}
    rests_on = {"table_sha256": hashlib.sha256(st.TABLE.read_bytes()).hexdigest(), "check_word_sha256": hashlib.sha256(check_word.MAP.read_bytes()).hexdigest(),
                "frames": {content: base["from"] for content, base in bases.items()}}
    return predict(design, census, st.stored_table(design), bases, json.loads(check_word.MAP.read_text()), rests_on)


def main() -> int:
    try:
        said = now()
    except (OSError, ValueError) as e:
        print(f"REFUSED: nothing can be said from what is stored: {e}"); return 2
    print(json.dumps(said, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
