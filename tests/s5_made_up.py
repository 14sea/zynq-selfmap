"""What the tests of S5 share: the made-up device, and the family s5a on the twin.

The made-up device is the one of the stage-8 tests (test_prober_s2_2): 55 frames of block type 0 in six columns. The
512 LUTs are put where a test says. By default a LUT's 64 cells lie in four frames next to each other in one half word,
200 LUTs to a group of four frames — in three groups of the column of 30 frames —, but **not by the six moves of S2**:
the address is first mixed, so that a program that assumed S2's layout would be wrong here. In the frames of the LUTs
word 50 holds check bits, made up: each the sum, without carry, of many cells of its own frame — the thing the members
of words are for. Nothing here says the device is so."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import s2_3_judge  # noqa: E402
import s5_judge  # noqa: E402
import s5_states as st  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
import test_prober_s2_3 as T  # noqa: E402
from s2_5_made_up import once  # noqa: E402,F401

DESIGN = json.loads(st.DESIGN.read_text())
ID = int(DESIGN["id"], 16)
GROUPS = (0xB84, 0xB88, 0xB8C)                            # the lowest frame of each group of four
CHECK_WORD, CHECKS = 50, 13                               # where the made-up check bits of a frame lie, and how many
LUTS_A_GROUP = 200
CTL0 = "0x00000501"


def at(n: int) -> tuple[int, int, int]:
    """Where cell n shows in the made-up device: (frame address, word, bit)."""
    lut, a = divmod(n, 64)
    group, half = divmod(lut, LUTS_A_GROUP)
    mixed = (a * 37 + 11) % 64                             # one to one, and no order of S2's
    word = half // 2 + (1 if half // 2 >= CHECK_WORD else 0)
    return GROUPS[group] + mixed % 4, word, 16 * (half % 2) + mixed // 4


def places(moved: dict | None = None, inverted=(), without=(), checks: bool = True) -> list[tuple[int, int, int, int, list[int]]]:
    """What shows: (frame address, word, bit, inverted, the cells it hangs on). `moved`: {cell: place}; `inverted`: cells
    shown inverted; `without`: cells that show nowhere."""
    moved = moved or {}
    out = [(*moved.get(n, at(n)), int(n in inverted), [n]) for n in range(st.CELLS) if n not in without]
    if checks:
        by_frame: dict[int, list[int]] = {}
        for far, _, _, _, of in out:
            by_frame.setdefault(far, []).append(of[0])
        for far, its in sorted(by_frame.items()):
            for b in range(CHECKS):
                of = [n for n in its if st.hashed(1_000_000 + n) >> b & 1]
                if b < CHECKS - 1 and len(of) % 2 == 0:    # all but the last hang on an odd number: they follow zero and one as a cell does
                    of.pop()
                elif b == CHECKS - 1 and len(of) % 2:
                    of.pop()
                out.append((far, CHECK_WORD, b, 0, of))
    return out


def known_for(member: str, reads_a_run: int | None = 10, **more) -> dict:
    known = dict(DESIGN, census=T8.census(), member=member, **more)
    return known if reads_a_run is None else dict(known, reads_a_run=reads_a_run)


SHARES = st.shares(T8.census(), {"reads_a_run": 10})
CANDIDATES = {"frames_with_candidates": [f"{g + f:#010x}" for g in GROUPS for f in range(4)]}


def known(member: str, **more) -> dict:
    return known_for(member, **({"candidates": CANDIDATES} if st.kind_of(member) == st.OVER else {}), **more)


def twin(member: str, share: int | None = None, shows=None, holds: str | None = None, k: dict | None = None, **over) -> tuple[dict, T.Run, dict]:
    """One run on the twin: the plan made as the host makes it, what the prober did with it, and what was known. `holds`:
    the member the design is loaded with, if it is not the one the run is planned for."""
    k = known(member) if k is None else k
    p = st.plan(st.kind_of(member), share, k, k["census"], k.get("candidates"))
    over.setdefault("w26", ID)
    words = holds if isinstance(holds, (list, tuple)) else st.contents(holds or member)
    r = T.Run(states=p["states"], reads=p["reads"], entries=p["entries"], w19=p["may_write"], cells=[],
              design_e=(words, places() if shows is None else shows), **over)
    return p, r, k


def judged(p: dict, r: T.Run, k: dict, words=None) -> dict:
    return s5_judge.judge(r.words if words is None else words, k, s2_3_judge.planned_words(r.params, p["reads"], p["entries"], DESIGN))


def prepared() -> None:
    """The sets are written by the image's tests, and the bitstreams staged by them."""
    import test_s2_3_host as H9
    once("the sets and the designs", H9.prepared)


def run_board(member: str, share: int | None, out: Path, k: dict | None = None, shows=None, holds: str | None = None, fault: str = "", exp: dict | None = None, **quirks):
    """A run of a set of S5 through the run script, on the pretend board, over the made-up device."""
    import zlib
    import s1a_run
    import scratch_dirs
    import test_s2_2_host as H8
    import test_s2_3_host as H9
    prepared()
    k = known(member) if k is None else k
    stage = st.set_of(member)
    exp = s1a_run.with_plan(stage, json.loads(s1a_run.STAGES[stage]["expected"].read_text()) if exp is None else exp, share, k)
    reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
    pl = s1a_run.pl_file(exp).read_bytes()
    tmp = Path(scratch_dirs.mkdtemp(prefix="smb5_"))
    (tmp / "einit.txt").write_text("".join(f"{w:x}\n" for w in st.contents(holds or member)))
    (tmp / "emap.txt").write_text(map_text(shows))
    quirks.setdefault("pl_id", ID)
    u = H9.Board9(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "s5a", "SM_EINIT": str(tmp / "einit.txt"), "SM_EMAP": str(tmp / "emap.txt")},
                  **H8.device(k["census"], reads), **quirks)
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), k, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          "s5%06x.bin" % (zlib.crc32(f"{member}{share}".encode()) & 0xFFFFFF), stage)
    return rec, u, out


def map_text(shows=None) -> str:
    if shows is None:
        return once("the map as text", lambda: map_text(places()))
    return "".join(f"{far:x} {w} {b} {inv} {len(of)} {' '.join(map(str, of))}\n" for far, w, b, inv, of in shows)
