"""A made-up device for the tests of the search and of the two steps after it (BRAM.16, BRAM.17, BRAM.14 made again):
the made-up bram_b of tests/bramw_made_up.py with its memories laid otherwise — the two of a pair in the same six
frames, the one in the low twelve bits of two words of a frame and the other twelve bits further up in the two words
after them; so that between the highest cell of the one and the lowest of the other lie thirty-two bits that are no
cell — as many as the board's table has there, so that a run of the search has as many writes as the board's and its
result the same layout — and one of them is one of the ten places of a frame that read one.

What a write needs is the twin's to say (SM_HGATE), and `gates` writes it: as the board showed on 2026-12-26, or one of
the other things it has not shown. Nothing here is the device's."""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramp_judge  # noqa: E402
import bramp_states as st  # noqa: E402
import bramw_made_up as W  # noqa: E402
import s2_2_shares  # noqa: E402
import scratch_dirs  # noqa: E402
from bramw_made_up import A_WORD, CELLS, FRAMES, HALVES, ROWS, WIDTH, census, design, once  # noqa: E402,F401
from test_prober_s4 import COR1, CTL0, IDCODE  # noqa: E402

LOW_WORD = 13                                             # the first word of a pair's cells; the pairs 6 and 7 ten words further up
ONE_BIT = 17                                              # the bit of the ten places that read one
UP = 12                                                   # the memory on the high side has its cells this many bits further up its words
GAP = [(LOW_WORD + 1, b) for b in range(A_WORD, 32)] + [(LOW_WORD + 2, b) for b in range(UP)]   # the bits between the cells of the two memories of the pairs 0 to 5
K_ONE = GAP.index((LOW_WORD + 1, ONE_BIT))                # the number of the one among them that reads one


NOT_STORED = ("bram_18_17A6", "bramp_prediction")        # under evidence/: what the search made again left, and what is said beforehand of the two steps after it


def tree_where_no_search_is_stored() -> Path:
    """A tree like this one in which the search made again has left nothing and nothing is said beforehand of the two
    steps after it, made once. The programs are copied, since each finds the repository from where it lies; everything
    else is there by links, but those two directories of evidence, which are left out. It is no git checkout. What the
    programs say for want of a search is asked there, now that one is stored here (2026-12-28; docs/bram_plan.md,
    section 65) — as tests/s5_6_made_up.py does for S5.6."""
    def make():
        tree = Path(scratch_dirs.mkdtemp(prefix="smtreebramp_"))
        shutil.copytree(ROOT / "host", tree / "host", ignore=shutil.ignore_patterns("__pycache__"))
        for q in sorted(ROOT.iterdir()):
            if q.name not in ("host", "evidence", ".git"):
                os.symlink(q, tree / q.name)
        (tree / "evidence").mkdir()
        for q in sorted((ROOT / "evidence").iterdir()):
            if q.name not in NOT_STORED:
                os.symlink(q, tree / "evidence" / q.name)
        return tree
    return once("a tree where no search is stored", make)


def at(n: int) -> tuple[int, int, int]:
    """Where cell n shows: (frame address, word, bit)."""
    half, index, bit = n >> 15, n >> 5 & 1023, n & 31
    pair = half // 2
    mixed = ((index * WIDTH + bit) * 53 + 7 + 7 * half) % CELLS
    frame, slot = mixed % FRAMES, mixed // FRAMES
    return ROWS[pair % 6 // 3][1] + ((2 + pair % 3) << 7) + frame, LOW_WORD + 10 * (pair // 6) + 2 * (half % 2) + slot // A_WORD, slot % A_WORD + UP * (half % 2)


def shows(inverted=()) -> list:
    return [(*at(n), int(n in inverted), [n]) for n in W.numbers()]


def table():
    return once("the table of the made-up bram_b with a gap", lambda: W.table(shows()))


def frames_with(content: str) -> dict[int, list[int]]:
    return once(("the frames of the made-up bram_b with a gap", content), lambda: W.frames_with(content, shows()))


def background() -> dict[int, list[int]]:
    out = {far: list(frame) for far, frame in frames_with(st.CONTENT[st.SEARCH]).items()}
    for far, w, b, _, _ in shows():
        out[far][w] &= ~(1 << b)
    return out


def base(content: str) -> dict:
    return {"content": content, "frames": {far: tuple(frame) for far, frame in frames_with(content).items()}, "from": ["the made-up device"], "die": W.DIE}


FOUND = {"low": K_ONE, "high": K_ONE}                     # what a search of the made-up device finds where it is as the board showed


def known(step: int, places: dict | None = None, **more) -> dict:
    out = dict(design(), census=census(), table=table(), as_stored=base(st.CONTENT[step]), check_word=W.check_map(),
               registers_under_s2a={"IDCODE": f"{IDCODE:#010x}", "CTL0": f"{CTL0:#010x}", "STAT": "0x00000000", "COR0": "0x00000000"}, cor1_in_s4_0=f"{COR1:#010x}")
    if step != st.SEARCH:
        out["places"] = dict(FOUND if places is None else places)
    out.update(more)
    return out


def plan(step: int, index: int, places: dict | None = None) -> dict:
    found = FOUND if places is None else places
    return once(("the plan of the made-up bram_b with a gap", step, index, tuple(sorted(found.items()))),
                lambda: st.plan_of(step, index, design(), census(), table(), frames=base(st.CONTENT[step])["frames"], places=found))


# ---------------------------------------------------------------------------------------------- what a write needs
def tiles() -> list[tuple[int, int]]:
    """(the first word of a pair's cells, the word with its gap) for the two heights at which pairs lie."""
    return [(LOW_WORD + 10 * up, LOW_WORD + 10 * up + 1) for up in (0, 1)]


def gates(model: str = "as found", fixed: bool = True) -> str:
    """The twin's file of gates (SM_HGATE): word, bit, what it reads, what it must be sent as, the first and the last
    position of the cells behind it.

        "as found"      the bit that reads one must be sent as zero, for the cells of both memories
        "its own"       that, for the memory on the low side; for the one on the high side another bit of the gap,
                        which reads zero and must be sent as one
        "two"           the cells of the memory on the high side lie behind both: no bit alone lets one keep its write
        "none"          no bit is needed: every write is kept
        "all but one"   one bit of the gap, which reads zero, must be sent as zero: a write is kept unless that bit is the
                        one sent other than it reads

    `fixed`: every other bit of the gap of the pairs 0 to 5 — the search's pair is one of them — reads zero whatever it
    was sent (it is a gate with no cell behind it); without it such a bit keeps what it was sent, as any bit of a frame
    that is no cell does in the twin."""
    lines = []
    for low, gap in tiles():
        lo, mid, hi = 32 * low, 32 * (low + 2) + UP, 32 * (low + 3) + UP + A_WORD - 1
        if model == "as found":
            lines.append((gap, ONE_BIT, 1, 0, lo, hi))
        elif model == "its own":
            lines += [(gap, ONE_BIT, 1, 0, lo, mid - 1), (gap, ONE_BIT + 3, 0, 1, mid, hi)]
        elif model == "two":
            lines += [(gap, ONE_BIT, 1, 0, lo, hi), (gap, ONE_BIT + 3, 0, 1, mid, hi)]
        elif model == "none":
            lines.append((gap, ONE_BIT, 1, 0, 32 * gap + ONE_BIT, 32 * gap + ONE_BIT))
        elif model == "all but one":
            lines += [(gap, ONE_BIT, 1, 0, 32 * gap + ONE_BIT, 32 * gap + ONE_BIT), (gap, ONE_BIT + 3, 0, 0, lo, hi)]
        else:
            raise ValueError(model)
        if fixed and low == LOW_WORD:
            taken = {(w, b) for w, b, *_ in lines}
            lines += [(w, b, 0, 0, 32 * w + b, 32 * w + b) for w, b in GAP if (w, b) not in taken]
    return "".join(" ".join(map(str, line)) + "\n" for line in lines)


def gate_file(model: str = "as found", fixed: bool = True) -> str:
    def make():
        path = Path(scratch_dirs.mkdtemp(prefix="smgates_")) / "hgate.txt"
        path.write_text(gates(model, fixed))
        return str(path)
    return once(("a file of gates", model, fixed), make)


class Run(W.Run):
    """One run of stage 10 on the twin with the made-up bram_b with a gap behind the offsets."""

    def __init__(self, p: dict, model: str | None = "as found", fixed: bool = True, fault: str = "", env: dict | None = None, **over) -> None:
        full = dict(env or {})
        if model is not None:
            full["SM_HGATE"] = gate_file(model, fixed)
        super().__init__(p, fault=fault, shows=shows(), frames=background(), env=full, **over)


def judged(step: int, index: int, r: Run, words=None, kn: dict | None = None, planned=None) -> dict:
    return bramp_judge.judge_run(r.words if words is None else words, known(step) if kn is None else kn, r.planned if planned is None else planned, step, index)


def clean(step: int, index: int, model: str = "as found", fixed: bool = True) -> tuple[Run, dict]:
    def make():
        r = Run(plan(step, index), model, fixed)
        return r, judged(step, index, r)
    return once(("a clean run of the made-up bram_b with a gap", step, index, model, fixed), make)


def planned_words(p: dict, **over) -> list[int]:
    return W.params(p, **over) + s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"]


def the_set(step: int, index: int, places: dict | None = None) -> dict:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's. The
    envelope is that of a set of the search, which the build always writes: the sets of the two steps after it are
    written only once a search is stored, and theirs differ from it in the lists and in what the stage is called."""
    def make():
        import s1a_run
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)
        p = plan(step, index, places)
        exp = json.loads(s1a_run.STAGES[st.set_name(st.SEARCH, 0)]["expected"].read_text())
        par = list(exp["params"])
        for k, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
            par[k] = f"{v:08x}"
        return dict(exp, stage=f"{p['kind']} (the made-up device)", params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])],
                    acc=[f"{w:08x}" for w in p["acc"]], wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])
    return once(("the set of the made-up bram_b with a gap", step, index, tuple(sorted((places or FOUND).items()))), make)


class registered:
    """The sets of all three steps in the run script's table while a test runs: those of the two steps after the search
    are not there while no search is stored."""

    def __enter__(self):
        import s1a_run
        self.was = dict(s1a_run.STAGES)
        for name, layout in bramp_judge.SETS.items():
            s1a_run.STAGES.setdefault(name, {"judge": layout, "expected": ROOT / "build" / "prober" / f"expected_{name}.json", "known": st.DESIGN,
                                             "census": s2_2_shares.CENSUS, "bramp": layout.RUN, "s4_0": s1a_run.S4_0_VERDICT})
        return self

    def __exit__(self, *exc) -> None:
        import s1a_run
        s1a_run.STAGES.clear(); s1a_run.STAGES.update(self.was)


def run_board(step: int, index: int, out: Path | None = None, fault: str = "", model: str = "as found", fixed: bool = True, places: dict | None = None,
              exp: dict | None = None, env: dict | None = None, prepare=None, **quirks):
    """A run through the run script, on the pretend board, over the made-up device. `prepare(board)`: called with the
    pretend board before anything is sent to it."""
    import zlib
    import s1a_run
    import test_s2_2_host as H8
    import test_s4_host as H
    name = st.set_name(step, index)
    kn = known(step, places)
    with registered():
        exp = s1a_run.with_cor1(name, the_set(step, index, places), kn) if exp is None else exp
        out = Path(scratch_dirs.mkdtemp(prefix="smoutbramp_")) if out is None else out
        out.mkdir(parents=True, exist_ok=True)
        for what, made in (("list", s1a_run.list_bytes), ("acc", s1a_run.acc_bytes), ("wblk", s1a_run.wblk_bytes)):
            (out / f"{what}.bin").write_bytes(made(exp))
        exp = dict(exp, **{f"{what}_file": str(out / f"{what}.bin") for what in ("list", "acc", "wblk")})
        tmp = Path(scratch_dirs.mkdtemp(prefix="smbbramp_"))
        (tmp / "hmap.txt").write_text(W.map_text(shows()))
        (tmp / "hcheck.txt").write_text(W.check_text())
        pl = s1a_run.pl_file(exp).read_bytes()
        quirks.setdefault("pl_id", W.ID)
        quirks.setdefault("frames", background())
        u = H.Board10(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "bram_b", "SM_BRAM": f"{HALVES} {W.WORDS}", "SM_HMAP": str(tmp / "hmap.txt"),
                                                             "SM_HCHECK": str(tmp / "hcheck.txt"), "SM_HGATE": gate_file(model, fixed), **(env or {})},
                      **H8.device(census(), plan(step, index, places)["reads"]), **quirks)
        u.card[exp["pl_design"]["card_name"]] = pl
        if prepare is not None:
            prepare(u)
        rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), kn, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                              "brmp%05x.bin" % (zlib.crc32(name.encode()) & 0xFFFFF), name)
    return rec, u, out
