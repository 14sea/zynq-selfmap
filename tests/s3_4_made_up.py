"""What the tests of S3.4 share: the made-up device, the design s3b on the twin and on the pretend board.

The made-up device is the one of the stage-8 tests (test_prober_s2_2): 55 frames of block type 0 in six columns. Where
the design's 1,776 probes show in it is whatever a test says (the twin's SM_DMAP). By default every site has a frame
by its column of sites and its half, two words by its row, and its eight positions at eight bits of those two — all
shown inverted. Nothing here says the device is so; the tests give the model other answers too."""
from __future__ import annotations

import json
import re
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import scratch_dirs  # noqa: E402
import s1a_run  # noqa: E402
import s3_4_judge  # noqa: E402
import s3_4_states as st  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_s2_2_host as H8  # noqa: E402
import test_s2_3_host as H9  # noqa: E402

DESIGN = json.loads((ROOT / "pl" / "s3b" / "design.json").read_text())
ID = int(DESIGN["id"], 16)
AT = DESIGN["probes"]["at"]
SITES = st.sites(DESIGN)
CTL0 = "0x00000501"
XY = [tuple(int(v) for v in re.fullmatch(r"SLICE_X(\d+)Y(\d+)", a["name"]).groups()) for a in AT]
# The made-up layout. A column of sites and its neighbour of the next number share two frames next to each other; the
# eleven pairs of the upper rows lie in the column of 30 frames, those of the lower rows in the two short columns.
PAIRS = sorted({x - (x & 1) for x, _ in XY})             # the even numbers of the columns of sites
TOP, BOTTOM = 0xB80, (0x400A00, 0x400A02)                # upper rows: two frames a pair from here; lower rows: X16 and X17, and all the others
POSITION = ((0, 2), (0, 27), (1, 4), (1, 25), (0, 7), (0, 21), (1, 10), (1, 18))   # position k: (which of the row's two words, the bit)
FF_STOP, FF_COUNTER, FF_OPERATIONS, FF_CAPTURES = st.PROBES, st.PROBES + 8, st.PROBES + 40, st.PROBES + 56   # the twin's numbers of the design's other flip-flops
FF_DIFFERED, FF_NO_OPERATION, FF_ZERO, FF_BOTH = st.PROBES + 72, st.PROBES + 73, st.PROBES + 74, st.PROBES + 75
# The design's other flip-flops, in the first share: the stop, four bits of the counter, three of each count.
OTHERS = ([(FF_STOP, 0xA01, 3, 7, 0)] + [(FF_COUNTER + b, 0xA80, 1, b, 0) for b in range(4)]
          + [(FF_OPERATIONS + b, 0xB00, 2, 1 + b, 0) for b in range(3)] + [(FF_CAPTURES + b, 0xB03, 4, b, 0) for b in range(3)])


def at(p: int) -> tuple[int, int, int]:
    """Where probe p shows in the made-up device."""
    s, k = divmod(p, st.POSITIONS)
    x, y = XY[s]
    if y >= 50:
        far = TOP + 2 * PAIRS.index(x - (x & 1)) + (x & 1)
    else:
        far = BOTTOM[0 if x in (16, 17) else 1] + (x & 1)
    return far, 2 * (y % 50) + POSITION[k][0], POSITION[k][1]


def d_map(probes=range(st.PROBES), moved: dict | None = None, as_it_is=(), others=OTHERS) -> list[tuple[int, int, int, int, int]]:
    """Where flip-flops show: (flip-flop, frame address, word, bit, inverted). `moved`: {probe: place} for probes put
    elsewhere; `as_it_is`: the probes not shown inverted; `others`: the design's other flip-flops."""
    moved = moved or {}
    return [(p, *moved.get(p, at(p)), int(p not in as_it_is)) for p in probes] + list(others)


def known_for(find: int | None = 10, which: int | None = 3, **more) -> dict:
    """What is known of the made-up device. With ten reads a run part 1 has three shares: 7, 10 and 3 reads; with three,
    part 2 has three runs over the eight reads the default layout's places lie in: 3, 3 and 2."""
    known = dict(DESIGN, census=T8.census(), ctl0_in_s2_2=CTL0, ctl0_in_part_1=CTL0, **more)
    limits = {k: v for k, v in ((st.FIND, find), (st.WHICH, which)) if v is not None}
    return dict(known, reads_a_run=limits) if limits else known


KNOWN = known_for()
SHARES = st.shares(st.FIND, KNOWN, KNOWN["census"])


def candidates(cells=None, known: dict | None = None) -> dict:
    """What part 1's chain would write of the default layout (or of `cells`), without running it: the probes' places,
    each with its sense and what it reads as loaded."""
    cells = d_map(others=()) if cells is None else [c for c in cells if c[0] < st.PROBES]
    places = sorted({"far": f"{far:#010x}", "word": w, "bit": b, "inverted": bool(inv), "as_loaded": (SITES[p // 8][1] >> (p % 8) & 1) ^ inv}.items()
                    for p, far, w, b, inv in cells)
    places = [dict(e) for e in places]
    by_frame: dict[str, int] = {}
    for e in places:
        by_frame[e["far"]] = by_frame.get(e["far"], 0) + 1
    return {"schema": st.FOUND_BY, "design": (KNOWN if known is None else known)["name"], "candidates": len(places),
            "runs": [{"dir": f"run{k:02d}", "share": k, "result_sha256": f"{k:064x}"} for k in range(len(SHARES))],   # made up: no run was made
            "frames_with_candidates": dict(sorted(by_frame.items())), "places": sorted(places, key=lambda e: (int(e["far"], 16), e["word"], e["bit"]))}


_memo: dict = {}


def once(name, make):
    """What several tests look at, made when the first of them asks and kept — in a test, not in setUpClass."""
    if name not in _memo:
        try:
            _memo[name] = (make(), None)
        except Exception as e:                           # kept as well: the tests after it fail the same way, at once
            _memo[name] = (None, e)
    value, error = _memo[name]
    if error is not None:
        raise error
    return value


def alike(test, got, want, what: str = "") -> None:
    """Two large things held to be the same, without the line-by-line difference unittest makes of them when they are
    not — which, of thousands of lines that all differ, takes longer than a suite may."""
    if got == want:
        return
    if isinstance(got, dict) and isinstance(want, dict):
        keys = [k for k in want if k not in got or got[k] != want[k]] + [k for k in got if k not in want]
        test.fail(f"{what}: not the same — {len(keys)} key(s) differ or are on one side only, the first {keys[0]!r}: "
                  f"{str(got.get(keys[0], 'not there'))[:160]} for {str(want.get(keys[0], 'not there'))[:160]}")
    if isinstance(got, list) and isinstance(want, list) and len(got) == len(want):
        i = next(i for i, (x, y) in enumerate(zip(got, want)) if x != y)
        test.fail(f"{what}: not the same — the first of them at {i}: {str(got[i])[:160]} for {str(want[i])[:160]}")
    test.fail(f"{what}: not the same ({type(got).__name__} of {len(got)} for {type(want).__name__} of {len(want)})")


def run34(kind: str, share: int, known: dict | None = None, out: Path | None = None, cells=None, fault: str = "", env: dict | None = None,
          change=None, given=None, **quirks):
    """A run of a set of the step through the run script, on the pretend board, over the made-up device. `cells`: where
    flip-flops show. `change`: the set with its plan, altered. `given`: what the run script is handed as known, altered."""
    H9.prepared()
    stage = s3_4_judge.SETS[kind]
    known = KNOWN if known is None else known
    exp = s1a_run.with_plan(stage, json.loads(s1a_run.STAGES[stage]["expected"].read_text()), share, known)
    if change is not None:
        exp = change(exp)
    reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
    out = Path(scratch_dirs.mkdtemp(prefix="smout34_")) / "run" if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
    pl = s1a_run.pl_file(exp).read_bytes()
    tmp = Path(scratch_dirs.mkdtemp(prefix="smd_"))
    (tmp / "dmap.txt").write_text("".join("%d %x %d %d %d\n" % c for c in (d_map() if cells is None else cells)))
    quirks.setdefault("pl_id", ID)
    u = H9.Board9(fault, far_rule="skip", cells=[], env=dict({"SM_DESIGN": "s3b", "SM_DMAP": str(tmp / "dmap.txt")}, **(env or {})),
                  **H8.device(known["census"], reads), **quirks)
    if not quirks.get("card_is_empty"):
        u.card["s3b.bit"] = pl
    handed = known if given is None else given(json.loads(json.dumps(known)))
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), handed, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          f"s34{kind[0]}00{share:02x}.bin", stage)
    return rec, u, out, exp


def planned(exp: dict) -> list[int]:
    return s1a_run.planned_words({k: v for k, v in exp.items() if k not in ("list_file", "acc_file")})


def where(v: dict, name: str) -> list[tuple]:
    return sorted((int(e["far"], 16), e["word"], e["bit"]) for e in v["finding"][name])


def prediction(known: dict | None = None, moved: dict | None = None) -> dict:
    """A prediction of the form part 0 writes, made for the made-up device from the default layout: for the SLICEM
    sites the place of every probe — with the sense for those of FDRE — and for the SLICEL sites the column of the
    census they show in. `moved`: {probe: place} for places it says otherwise."""
    import s3_4_predict
    census = (KNOWN if known is None else known)["census"]
    where = s3_4_predict.column_of(census)
    moved = moved or {}
    sites = []
    for a in AT:
        s = a["site"]
        half, column = where[at(8 * s)[0]]
        said = {"site": s, "name": a["name"], "kind_of_site": a["kind_of_site"], "primitive": a["primitive"], "half": half, "census_column": column}
        if a["kind_of_site"] == "SLICEM":
            said["probes"] = [{"probe": 8 * s + k, "position": DESIGN["probes"]["positions"][k], "far": f"{far:#010x}", "word": w, "bit": b,
                               "inverted": True if a["primitive"] == "FDRE" else None}
                              for k in range(8) for far, w, b in (moved.get(8 * s + k, at(8 * s + k)),)]
        sites.append(said)
    return {"schema": "s3_4_prediction", "sites": sites}
