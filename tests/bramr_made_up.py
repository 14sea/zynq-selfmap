"""What the tests of BRAM.18, the search made again, share: its plans, sets and runs over the made-up device of
tests/bramp_made_up.py — a gap of thirty-two bits of which the sixth reads one, and the twin's own models of which bit
lets a memory take a frame.

**The twin has no bit that is more than one frame's, and none that does not go back:** a bit of its gap either keeps,
in its own frame, what it is sent, or reads the same whatever it is sent. What the board showed of the first bit of
its gap on 2026-12-27 — sent as one, it reads one in the frame after as well — and a bit that does not go back, the
tests have only by changing the words of a result afterwards (`shown_in_the_frame_after`, `not_back`). Nothing here
is the device's.

**A run made as the experiment's two were** (`run_board`, `made_as`): by the run script in the place of the search's
set of that side, with the step's set and judge given it — evidence/bram_16r_17A6/run_16r.py on the branch
exp/bram-gap; docs/bram_plan.md, section 60.4. Its record names the stage and the layout of its result as bram_16_0
or bram_16_1."""
from __future__ import annotations

import json
import shutil
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bramp_made_up as M  # noqa: E402
import bramp_states as st  # noqa: E402
import bramr_judge  # noqa: E402
import bramr_second_reader as second_reader  # noqa: E402
import bramr_states as R  # noqa: E402
import bramw_made_up as W  # noqa: E402
import s2_2_shares  # noqa: E402
import scratch_dirs  # noqa: E402
from bramp_made_up import K_ONE, once  # noqa: E402,F401

FRAME, REC, D, DATA = 101, 480, 76, 23                    # words of a frame and of a record; where a record's data begin; where the frames lie in a write's stream
SEARCH = st.SEARCH
ALL = list(range(32))


def but(*ks: int) -> list[int]:
    return [k for k in ALL if k not in ks]


def frames() -> dict:
    return M.base(st.CONTENT[SEARCH])["frames"]


def plan(side: int) -> dict:
    return once(("the plan of the search made again over the made-up bram_b with a gap", side), lambda: R.plan(side, M.design(), M.census(), M.table(), frames()))


def known(**more) -> dict:
    return M.known(SEARCH, **more)


def gap(side: int = 0) -> list[tuple[int, int]]:
    return [(b["word"], b["bit"]) for b in plan(side)["gap"]]


def run(side: int, model: str = "as found", fixed: bool = False, fault: str = "") -> M.Run:
    """A run of a side on the twin. `fixed`: every bit of the gap but the model's own reads the same whatever it is sent."""
    return once(("a run of the search made again over the made-up bram_b with a gap", side, model, fixed, fault), lambda: M.Run(plan(side), model, fixed, fault=fault))


def judged(side: int, r: M.Run, words=None, kn: dict | None = None, planned=None) -> dict:
    return bramr_judge.judge(list(r.words) if words is None else list(words), known() if kn is None else kn, r.planned if planned is None else planned, side)


def clean(side: int, model: str = "as found", fixed: bool = False) -> tuple[M.Run, dict]:
    def make():
        r = run(side, model, fixed)
        return r, judged(side, r)
    return once(("a judged run of the search made again over the made-up bram_b with a gap", side, model, fixed), make)


def second(side: int, words) -> dict:
    """What the second reader says of a result of a side: it is given the words, where the cell and the gap lie, and
    what the gap reads in the two stored frames — and nothing of the plan."""
    p = plan(side)
    far, cell, where = p["write"][0]["address"], p["cells"][0], gap(side)
    stored = [sum((frames()[f][w] >> b & 1) << k for k, (w, b) in enumerate(where)) for f in (far, far + 1)]
    return second_reader.read(list(words), (cell["word"], cell["bit"]), where, stored)


# ---------------------------------------------------------------------------------------------- what the twin cannot do
def at(hb: int, record: int, frame: int, word: int) -> int:
    """Where a word of a frame of a record of reads lies in a result whose header has `hb` words: the pad frame first."""
    return hb + REC * record + D + FRAME * (1 + frame) + word


def sent_at(hb: int, record: int, frame: int, word: int) -> int:
    """Where a word of a frame of a write's stream lies in the result."""
    return hb + REC * record + D + DATA + FRAME * frame + word


def record_of(side: int, words) -> dict[int, int]:
    """The record of each write of a result, by the write's number."""
    return {w["write"]: w["record"] for w in second(side, words)["writes"]}


def shown_in_the_frame_after(side: int = 0, words=None) -> list[int]:
    """The words of a whole run of a side (the clean run on the twin, if none are given), changed to what the board
    showed of the first bit of the gap: sent as one in the frame written, it reads one in the frame after as well;
    sent as zero, zero in both."""
    words = list(clean(side)[0].words if words is None else words)
    hb = words[7]
    bw, bb = gap(side)[0]
    rec = record_of(side, words)
    words[at(hb, rec[0] + 1, 1, bw)] |= 1 << bb           # reading C of the write that asked it
    for record in (rec[1] - 2, rec[1] - 1):               # readings A and B of the write that sends it back
        words[at(hb, record, 1, bw)] |= 1 << bb
    words[sent_at(hb, rec[1], 1, bw)] |= 1 << bb          # whose stream carries it as it was read
    return words


def not_back(side: int = 0, nth: int = 10, words=None, frame: int = 0) -> tuple[list[int], int]:
    """The words of a whole run of a side (the clean run on the twin, if none are given), changed so that the nth bit of
    the run's order does not go back: after its second write it reads one, and in every reading, stream and frame after
    it. `frame`: where it does so — 0, in the frame written; 1, in the frame after, where it then reads one from the
    write that asked it on (in the frame written it goes back as on the twin). The words, and the bit's number."""
    was = list(clean(side)[0].words if words is None else words)
    hb = was[7]
    p = plan(side)
    m = p["order"][nth]
    mw, mb = gap(side)[m]
    far = p["write"][0]["address"]
    rec = record_of(side, was)
    words = list(was)
    e_back = 2 * nth + 1
    if frame == 1:                                        # it shows in the frame after once it is asked: reading C of that write, and what the write after it reads and sends
        words[at(hb, rec[e_back - 1] + 1, 1, mw)] |= 1 << mb
        for record in (rec[e_back] - 2, rec[e_back] - 1):
            words[at(hb, record, 1, mw)] |= 1 << mb
        words[sent_at(hb, rec[e_back], 1, mw)] |= 1 << mb
    words[at(hb, rec[e_back] + 1, frame, mw)] |= 1 << mb
    for entry, record in rec.items():
        if entry > e_back:
            for k in (record - 2, record - 1, record + 1):
                words[at(hb, k, frame, mw)] |= 1 << mb
            words[sent_at(hb, record, frame, mw)] |= 1 << mb
    first_state = next(s for s, n in enumerate(_ends(p["parts"])) if e_back < n)      # the state whose writes it is among
    for k in range(was[3]):                               # and in the frames of that state and of those after it
        o = hb + REC * k
        if was[o + 1] == 0 and was[o + 15] < 0x100 and was[o + 12] >= first_state:
            for j in range(was[o + 14]):
                if was[o] + j == far + frame:
                    words[at(hb, k, j, mw)] |= 1 << mb
    return words, m


def _ends(parts: tuple[int, ...]) -> list[int]:
    """Of each state, how many writes have been made when its frames are read."""
    out, n = [], 0
    for part in parts:
        n += part
        out.append(n)
    return out


# ---------------------------------------------------------------------------------------------- the sets, and a run as the experiment's were made
def the_set(side: int) -> dict:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's."""
    def make():
        import s1a_run
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)
        p = plan(side)
        exp = json.loads(s1a_run.STAGES[R.set_name(side)]["expected"].read_text())
        par = list(exp["params"])
        for k, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
            par[k] = f"{v:08x}"
        return dict(exp, stage=f"{p['kind']} (the made-up device)", params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])],
                    acc=[f"{w:08x}" for w in p["acc"]], wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])
    return once(("the set of the search made again over the made-up bram_b with a gap", side), make)


class made_as:
    """The step's judge in the place of the search's, in the run script's table, while a run of a side is made: what
    the experiment's run script did for its two runs."""

    def __init__(self, side: int) -> None:
        self.stage = st.set_name(SEARCH, side)
        self.side = side

    def __enter__(self):
        import s1a_run
        self.was = s1a_run.STAGES[self.stage]
        s1a_run.STAGES[self.stage] = dict(self.was, judge=bramr_judge.SETS[R.set_name(self.side)])
        return self

    def __exit__(self, *exc) -> None:
        import s1a_run
        s1a_run.STAGES[self.stage] = self.was


def run_board(side: int, out: Path | None = None, fault: str = "", model: str = "as found", fixed: bool = False, exp: dict | None = None, prepare=None, **quirks):
    """A run through the run script, on the pretend board, over the made-up device, made as the experiment's were.
    `prepare(board)`: called with the pretend board before anything is sent to it."""
    import s1a_run
    import test_s2_2_host as H8
    import test_s4_host as H
    stage = st.set_name(SEARCH, side)
    kn = known()
    p = plan(side)
    exp = s1a_run.with_cor1(stage, the_set(side), kn) if exp is None else exp
    out = Path(scratch_dirs.mkdtemp(prefix="smoutbramr_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    for what, made in (("list", s1a_run.list_bytes), ("acc", s1a_run.acc_bytes), ("wblk", s1a_run.wblk_bytes)):
        (out / f"{what}.bin").write_bytes(made(exp))
    exp = dict(exp, **{f"{what}_file": str(out / f"{what}.bin") for what in ("list", "acc", "wblk")})
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbbramr_"))
    (tmp / "hmap.txt").write_text(W.map_text(M.shows()))
    (tmp / "hcheck.txt").write_text(W.check_text())
    pl = s1a_run.pl_file(exp).read_bytes()
    quirks.setdefault("pl_id", W.ID)
    quirks.setdefault("frames", M.background())
    u = H.Board10(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "bram_b", "SM_BRAM": f"{M.HALVES} {W.WORDS}", "SM_HMAP": str(tmp / "hmap.txt"),
                                                         "SM_HCHECK": str(tmp / "hcheck.txt"), "SM_HGATE": M.gate_file(model, fixed)},
                  **H8.device(M.census(), p["reads"]), **quirks)
    u.card[exp["pl_design"]["card_name"]] = pl
    if prepare is not None:
        prepare(u)
    with made_as(side):
        rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), kn, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                              "brmr%05x.bin" % (zlib.crc32(f"{model}{side}{fault}".encode()) & 0xFFFFF), stage)
    return rec, u, out


def stored_run(side: int, model: str = "as found", fault: str = "") -> tuple[dict, Path]:
    """A run of a side as the run script left it on the pretend board: its record, and its directory — which no test changes."""
    def make():
        rec, _, out = run_board(side, model=model, fault=fault)
        return rec, out
    return once(("a run of the search made again on the pretend board", side, model, fault), make)


def run_with(side: int, what: str = "as the board showed", model: str = "as found") -> Path:
    """A run of a side as the run script would have left it had the pretend board what the twin has not: the stored
    run of the pretend board with the words of its result changed, the checksums in its record those of the changed
    result, its verdict the judge's of it, and a log of the console beside it as a run of the board has one. A
    directory no test changes.

        "as the board showed"   the first bit of the gap reads in the frame after as well (shown_in_the_frame_after)
        "not back"              a bit of the gap does not go back (not_back)
        "as it came"            no word changed: on the twin a bit reads in its own frame alone"""
    def make():
        import s1a_run
        import s4_judge
        _, src = stored_run(side, model)
        out = Path(scratch_dirs.mkdtemp(prefix="smrunbramr_")) / "run"
        shutil.copytree(src, out)
        was = s4_judge.load(src / "result.bin")
        words = {"as the board showed": lambda: shown_in_the_frame_after(side, was), "not back": lambda: not_back(side, words=was)[0], "as it came": lambda: list(was)}[what]()
        raw = struct.pack("<%dI" % len(words), *words)
        (out / "result.bin").write_bytes(raw)
        rec = json.loads((out / "run.json").read_text())
        rec.update(board_crc32=f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}", host_crc32=f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}")
        (out / "run.json").write_text(json.dumps(rec, indent=1) + "\n")
        exp = s1a_run.with_cor1(R.set_name(side), the_set(side), known())
        (out / "verdict.json").write_text(json.dumps(bramr_judge.judge(words, known(), s1a_run.planned_words(exp), side), indent=1) + "\n")
        (out / "console.log").write_text(f"the console of a run of the {R.SIDES[side]} side on the pretend board\n")
        return out
    return once(("a run of the search made again as the run script would have left it", side, what, model), make)
