"""A second reader of a result of the search made again (BRAM.18), for the tests — docs/bram_plan.md, section 60.10.

What each write of a run did and what that makes the run's answer, **from the raw words of the result alone**, written
apart from the judge (host/bramr_judge.py; and the stage's, host/s4_judge.py): it reads no program of the host, and
where a word lies in a result is written out below, not taken from one.

It is given the words; where the cell lies in a frame; where the bits of the gap lie in a frame, in their numbering;
and what the gap reads in the two frames the read side stored. **It is not given the plan, the lists or the block.**
Which bit a write asked, and whether it turned the cell over, is taken from where the stream that was sent is other
than the reading before it; a write that turns the cell over with a bit that such a write has asked before is the
last one.

What it says, in its own words:

    kept            a write that turned the cell over, after which the cell reads as it was sent
    counted         such a write whose reading before had the gap of both frames as stored — and every one before it had
    kept_with       the bits whose first such write was counted and kept
    place           the one bit of kept_with, where the run ended whole (its status is 1), every bit was asked and sent
                    back, every write that turned the cell over counted, and there was a last write; None otherwise

Nothing here is the device's: it is the same arithmetic on the same words by another hand."""
from __future__ import annotations

FRAME = 101                                               # words of a frame
REC = 480                                                 # words of a record
DATA_AT = 76                                              # where a record's data begin: of a reading, a pad frame and then its frames; of a write, the stream
FRAMES_IN_A_STREAM_AT = 23                                # where the two frames lie in a stream
H_STATUS, H_RECORDS, H_ANOMALIES, H_WORDS, H_REC_WORDS, H_HDR_WORDS = 2, 3, 4, 5, 6, 7
R_FAR, R_KIND, R_CODE, R_STATE, R_FRAMES, R_OP = 0, 1, 2, 12, 14, 15
A_WRITE = 4                                               # the kind of a write's record; its op is the number of the write
READING_A, READING_B, READING_C = 0x400, 0x401, 0x402     # the ops of the three readings around a write


def other(x: list[int], y: list[int]) -> list[tuple[int, int, int]]:
    """Where two readings of two frames differ: (frame — 0 the one written, 1 the one after — word, bit)."""
    return [(i // FRAME, i % FRAME, b) for i, (p, q) in enumerate(zip(x, y)) if p != q for b in range(32) if (p ^ q) >> b & 1]


def read(words: list[int], cell: tuple[int, int], gap: list[tuple[int, int]], stored_gap: list[int]) -> dict:
    n, hdr = words[H_RECORDS], words[H_HDR_WORDS]
    if words[H_REC_WORDS] != REC or words[H_WORDS] != hdr + n * REC or len(words) < words[H_WORDS]:
        raise ValueError("the result is not a whole number of records after its header")
    rec = lambda i: words[hdr + REC * i: hdr + REC * (i + 1)]                    # noqa: E731
    two = lambda r: r[DATA_AT + FRAME: DATA_AT + 3 * FRAME]                      # noqa: E731 — the two frames of a reading, after the pad frame
    number = {place: k for k, place in enumerate(gap)}
    gap_of = lambda fr: [sum((fr[FRAME * j + w] >> b & 1) << k for k, (w, b) in enumerate(gap)) for j in (0, 1)]   # noqa: E731
    cw, cb = cell
    writes: list[dict] = []
    for i in range(n):
        r = rec(i)
        if r[R_KIND] != A_WRITE:
            continue
        if i < 2 or rec(i - 2)[R_OP] != READING_A or rec(i - 1)[R_OP] != READING_B or len({rec(i - 2)[R_FAR], rec(i - 1)[R_FAR], r[R_FAR]}) != 1:
            raise ValueError(f"record {i} is a write's, and readings A and B of its address are not the two records before it")
        before = two(rec(i - 1))
        sent = r[DATA_AT + FRAMES_IN_A_STREAM_AT: DATA_AT + FRAMES_IN_A_STREAM_AT + 2 * FRAME]
        differs = other(sent, before)
        w = {"write": r[R_OP], "record": i, "state": r[R_STATE], "address": r[R_FAR], "code": r[R_CODE], "reading_b_is_reading_a": two(rec(i - 2)) == before,
             "sent_other_than_read": sorted(differs), "turned": (0, cw, cb) in differs,
             "asked": sorted(number[wd, b] for f, wd, b in differs if f == 0 and (wd, b) in number),
             "sent_other_elsewhere": sorted(x for x in differs if x != (0, cw, cb) and not (x[0] == 0 and (x[1], x[2]) in number)),
             "gap_before": gap_of(before), "gap_sent": gap_of(sent), "cell_before": before[cw] >> cb & 1, "cell_sent": sent[cw] >> cb & 1}
        if i + 1 < n and rec(i + 1)[R_OP] == READING_C and rec(i + 1)[R_FAR] == r[R_FAR]:
            after = two(rec(i + 1))
            w.update(code_of_reading_c=rec(i + 1)[R_CODE], gap_after=gap_of(after), cell_after=after[cw] >> cb & 1, read_other_than_sent=sorted(other(after, sent)))
            if w["turned"]:
                w["kept"] = w["cell_after"] == w["cell_sent"]
        writes.append(w)
    bit = lambda value, k: [value[0] >> k & 1, value[1] >> k & 1]                # noqa: E731 — bit k of the gap in the frame written and in the frame after
    counted = True
    asked: dict[int, dict] = {}                           # by bit: its first write with the cell turned over
    back: dict[int, dict] = {}                            # by bit: its write with the cell not turned over
    last = None
    for w in writes:
        if len(w["asked"]) != 1:
            continue                                      # no write of the search made again: it is in "writes", and in no answer
        (k,) = w["asked"]
        if not w["turned"]:
            back.setdefault(k, w)
            continue
        counted = counted and w["gap_before"] == stored_gap and "cell_after" in w
        w["counted"] = counted
        if k in asked:
            last = w
        else:
            asked[k] = w
    every = words[H_STATUS] == 1 and len(asked) == len(back) == len(gap) and last is not None and all("gap_after" in w for w in list(asked.values()) + list(back.values()) + [last])
    kept_with = sorted(k for k, w in asked.items() if w["counted"] and w.get("kept"))
    not_counted = sorted(k for k, w in asked.items() if not w["counted"])
    counted_all = every and not not_counted and last["counted"]
    return {"status": words[H_STATUS], "records": n, "anomalies": words[H_ANOMALIES], "writes": writes,
            "kept": [w["write"] for w in writes if w.get("kept")], "not_kept": [w["write"] for w in writes if w.get("kept") is False],
            "kept_with": kept_with, "the_last_write_kept": None if last is None or not last["counted"] else last.get("kept"),
            "the_cell_stands_turned_over_at_the_end": bool(writes) and "cell_after" in writes[-1] and writes[-1]["cell_after"] != writes[0]["cell_before"],
            "bits_asked": sorted(asked), "bits_sent_back": sorted(back), "bits_whose_write_is_not_counted": not_counted,
            "bits_that_keep_what_they_are_sent": sorted(k for k, w in asked.items() if "gap_after" in w and bit(w["gap_after"], k)[0] != bit(w["gap_before"], k)[0]),
            "bits_that_show_in_the_frame_after": sorted(k for k, w in asked.items() if "gap_after" in w and bit(w["gap_after"], k)[1] != bit(w["gap_before"], k)[1]),
            "bits_not_back": sorted(k for k, w in back.items() if "gap_after" in w and bit(w["gap_after"], k) != bit(stored_gap, k)),
            "every_bit_asked_and_counted": counted_all, "place": kept_with[0] if counted_all and len(kept_with) == 1 else None}
