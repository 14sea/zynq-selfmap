"""A made-up device for the tests of the write side of block RAM (BRAM.12 to BRAM.14): the design bram_b with sixteen
memories of eight words, on the made-up device of tests/bram_made_up.py — two rows of block type 1, five columns of
seven frames each, cells in three columns of each row and in the first six frames of a column.

Two memories that are a pair lie in the same six frames, each in two words of a frame of its own, twelve cells a
word; the pairs 6 and 7 lie in the columns of the pairs 0 and 1, further up the frame. Every frame of block type 1
has the ten places that read one, and a check word: in the upper row what the frame's content gives with the
memories as loaded, in the lower row not that — so that a read of the upper row raises bit 5 only where a cell
stands turned over. Nothing here is the device's: the twin is given it as files."""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bram_made_up as MA  # noqa: E402
import bramb_states as bs  # noqa: E402
import bramw_judge  # noqa: E402
import bramw_states as st  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_states as st9  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
from bram_decode import packed  # noqa: E402
from bram_made_up import CHECK_WORD, CHECKS, ROWS, TEN_WORDS, census, device, mix  # noqa: E402,F401
from s2_5_made_up import once  # noqa: E402,F401
from test_prober_s1b0 import FRAMES as KNOWN_FRAMES, TWIN  # noqa: E402
from test_prober_s4 import COR1, CTL0, ID_SENT, IDCODE  # noqa: E402

DESIGN = json.loads(st.DESIGN.read_text())
ID = int(DESIGN["id"], 16)
HALVES, WORDS, WIDTH = 16, 8, 18                          # the made-up design: sixteen memories of eight words
CELLS, FRAMES, A_WORD = WORDS * WIDTH, 6, 12              # the cells of a memory; the frames it lies in; its cells in a word of a frame
REC = bramw_judge.REC
FRAME = 101


def at(n: int) -> tuple[int, int, int]:
    """Where cell n shows in the made-up device: (frame address, word, bit)."""
    half, index, bit = n >> 15, n >> 5 & 1023, n & 31
    pair = half // 2
    mixed = ((index * WIDTH + bit) * 53 + 7 + 7 * half) % CELLS    # one to one, and in no order of the design's
    frame, slot = mixed % FRAMES, mixed // FRAMES
    return ROWS[pair % 6 // 3][1] + ((2 + pair % 3) << 7) + frame, 10 + 10 * (pair // 6) + 2 * (half % 2) + slot // A_WORD, slot % A_WORD


def numbers() -> list[int]:
    return [h << 15 | i << 5 | b for h in range(HALVES) for i in range(WORDS) for b in range(WIDTH)]


def design(**more) -> dict:
    """The design as the made-up device has it: its description, with fewer memories of fewer words."""
    ram = dict(DESIGN["ram"], words=WORDS, halves=DESIGN["ram"]["halves"][:HALVES])
    return dict(DESIGN, ram=ram, **more)


def places(moved: dict | None = None, inverted=()) -> list[tuple[int, int, int, int, list[int]]]:
    """What shows: (frame address, word, bit, inverted, the cell it hangs on). `moved`: {cell: place}."""
    moved = moved or {}
    return [(*moved.get(n, at(n)), int(n in inverted), [n]) for n in numbers()]


def table(shows=None):
    """The table BRAM.7 would have made of the made-up device: a packed place for each cell, in the order of the cells."""
    if shows is None:
        return once("the table of the made-up bram_b for the write side", lambda: table(places()))
    out = array("q", [-1]) * (HALVES * WORDS * WIDTH)
    for far, w, b, inv, of in shows:
        n = of[0]
        out[((n >> 15) * WORDS + (n >> 5 & 1023)) * WIDTH + (n & 31)] = packed(far, 32 * w + b, inv)
    return out


def map_text(shows=None) -> str:
    return "".join(f"{far:x} {w} {b} {inv} {len(of)} {' '.join(map(str, of))}\n" for far, w, b, inv, of in sorted(places() if shows is None else shows))


def check_columns() -> list[int | None]:
    """A made-up check of a frame's content, as host/check_word.py has the device's: a number of thirteen bits for each
    place of a frame but the thirteen of the check itself."""
    out: list[int | None] = [(mix(7 * place + 3) & 0x1FFF) or 1 for place in range(32 * FRAME)]
    for b in range(CHECKS):
        out[32 * CHECK_WORD + b] = None
    return out


def check_map() -> dict:
    return {"word": CHECK_WORD, "bits": CHECKS, "columns": [None if c is None else f"{c:#06x}" for c in check_columns()]}


def check_text() -> str:
    """The same for the twin (SM_HCHECK): the thirteen bits of the check are each their own number."""
    return "\n".join(f"{1 << (place - 32 * CHECK_WORD) if c is None else c:x}" for place, c in enumerate(check_columns())) + "\n"


def frames_with(content: str, shows=None, checked_under: str = bs.LOADED_WITH) -> dict[int, list[int]]:
    """Every frame of block type 1 as the made-up device reads it with the memories holding a content: the ten places
    that read one, the cells, and the check word — what the content `checked_under` gives, but in the frames of the
    lower row that have cells: there, that with one bit more."""
    def make():
        cols = check_columns()
        out, good = {}, {}
        with_cells = {far for far, *_ in (places() if shows is None else shows)}
        for name in dict.fromkeys((checked_under, content)):
            words = bs.words_of(design(), name)
            for _, base in ROWS:
                for c in range(MA.COLUMNS_A_ROW):
                    for m in range(MA.FRAMES_A_COLUMN):
                        out[base + (c << 7) + m] = [0x00020000 if w in TEN_WORDS else 0 for w in range(FRAME)]
            for far, w, b, inv, of in (places() if shows is None else shows):
                n = of[0]
                out[far][w] |= ((words[(n >> 15) * WORDS + (n >> 5 & 1023)] >> (n & 31) & 1) ^ inv) << b
            if name == checked_under:
                for far, frame in out.items():
                    sum_ = 0
                    for place in range(32 * FRAME):
                        if frame[place // 32] >> place % 32 & 1:
                            sum_ ^= cols[place]
                    good[far] = sum_ ^ (far >= ROWS[1][1] and far in with_cells)
        for far, frame in out.items():
            frame[CHECK_WORD] = good[far]
        return out
    return once(("the frames of the made-up bram_b", content, checked_under), make) if shows is None else make()


def background() -> dict[int, list[int]]:
    """What the twin is given of the frames of block type 1: the frames with every cell's bit clear — the twin sets
    them from what the memories hold."""
    out = {far: list(frame) for far, frame in frames_with(bs.LOADED_WITH).items()}
    for far, w, b, _, _ in places():
        out[far][w] &= ~(1 << b)
    return out


DIE = f"{0x00545749 << 32 | 0x4E495754:#017x}"             # the number the twin gives for the die: no board's


def base(content: str) -> dict:
    """What the judge is given of the read side: every frame with the memories holding the content."""
    return {"content": content, "frames": {far: tuple(frame) for far, frame in frames_with(content).items()}, "from": ["the made-up device"], "die": DIE}


def known(step: int, **more) -> dict:
    """What the run script would give the judge of a run of a step, of the made-up device."""
    out = dict(design(), census=census(), table=table(), as_stored=base(st.CONTENT[step]), check_word=check_map(),
               registers_under_s2a={"IDCODE": f"{IDCODE:#010x}", "CTL0": f"{CTL0:#010x}", "STAT": "0x00000000", "COR0": "0x00000000"}, cor1_in_s4_0=f"{COR1:#010x}")
    out.update(more)
    return out


def plan(step: int, index: int) -> dict:
    return once(("the plan of the made-up bram_b", step, index), lambda: st.plan_of(step, index, design(), census(), table()))


def params(p: dict, **over) -> list[int]:
    w = [0] * 32
    w[0:10] = [0x31504D53, 1, 10, MA.LO, MA.HI, MA.REF, 0, len(p["states"]), 0, 1000]
    w[15] = 2 << 8                                        # the wait that touches no memory
    w[16] = len(p["reads"])
    w[18], w[19] = len(p["entries"]), p["may_write"]
    w[20], w[21], w[22], w[23] = p["writes"], ID_SENT, CTL0, COR1
    w[24], w[25], w[26] = T8.PL, T8.PL + 0x1F, ID
    w[28:32] = T8.SLCR_WORDS
    for k, v in over.items():
        w[int(k[1:])] = v                                 # w7=..., w19=...: a word of the block by its number
    return w


def planned_words(p: dict, **over) -> list[int]:
    """The words a run is held to: the parameter block, the list of reads, the list of accesses, the write block."""
    return params(p, **over) + s2_2_shares.list_words(p["reads"]) + p["acc"] + p["wblk"]


class Run:
    """One run of stage 10 on the twin with the made-up bram_b behind the offsets."""

    def __init__(self, p: dict, fault: str = "", shows=None, frames: dict | None = None, wblk=None, acc=None, checked: bool = True, env: dict | None = None, **over) -> None:
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smtwinbramw_"))
        self.params = params(p, **over)
        self.planned = self.params + s2_2_shares.list_words(p["reads"]) + (p["acc"] if acc is None else acc) + (p["wblk"] if wblk is None else wblk)
        every = dict(KNOWN_FRAMES); every.update(background()); every.update(frames or {})
        (tmp / "frames.txt").write_text("\n".join(" ".join(f"{x:x}" for x in [far] + list(ws)) for far, ws in every.items()) + "\n")
        for name, words in (("params", self.params), ("list", s2_2_shares.list_words(p["reads"])), ("acc", p["acc"] if acc is None else acc),
                            ("wblk", p["wblk"] if wblk is None else wblk)):
            (tmp / f"{name}.txt").write_text("\n".join(f"{x:x}" for x in words) + "\n")
        (tmp / "hmap.txt").write_text(map_text(shows))
        (tmp / "hcheck.txt").write_text(check_text())
        full = {n: v for n, v in os.environ.items() if not n.startswith("SM_")}
        succ, shown = device()
        full.update(SM_DESIGN="bram_b", SM_BRAM=f"{HALVES} {WORDS}", SM_HMAP=str(tmp / "hmap.txt"), SM_DIRTY="1", SM_FAR_RULE="skip",
                    SM_SUCC=",".join(f"{a:x}:{b:x}" for a, b in succ.items()), SM_SHOWS=",".join(f"{a:x}:{b:x}" for a, b in shown.items()),
                    SM_LIST=str(tmp / "list.txt"), SM_ACC=str(tmp / "acc.txt"), SM_WBLK=str(tmp / "wblk.txt"))
        if checked:
            full["SM_HCHECK"] = str(tmp / "hcheck.txt")
        if fault:
            full["SM_FAULT"] = fault
        full.update(env or {})
        done = subprocess.run([str(TWIN), "run", str(tmp / "frames.txt"), str(tmp / "params.txt"), str(tmp / "result.bin")], capture_output=True, text=True, env=full, timeout=300)
        if done.returncode:
            raise AssertionError(f"the twin ended with {done.returncode}: {done.stderr[-300:]}")
        raw = (tmp / "result.bin").read_bytes()
        self.words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        lines = [line.split() for line in done.stdout.splitlines()]
        self.violations = [" ".join(e) for e in lines if e and e[0] == "VIOLATION"]
        self.written = [e for e in lines if e and e[0] == "WRITE"]
        self.status, self.hb = self.words[2], self.words[7]

    def at(self, record: int, word: int = 0) -> int:
        """Where a word of a record lies in the result."""
        return self.hb + record * REC + word


def judged(step: int, index: int, r: Run, words=None, kn: dict | None = None, planned=None) -> dict:
    return bramw_judge.judge_run(r.words if words is None else words, known(step) if kn is None else kn, r.planned if planned is None else planned, step, index)


def clean(step: int, index: int) -> tuple[Run, dict]:
    def make():
        r = Run(plan(step, index))
        return r, judged(step, index, r)
    return once(("a clean run of the made-up bram_b", step, index), make)


def the_set(step: int, index: int) -> dict:
    """The set of a run as the build writes it, with the lists of the made-up device in the place of the board's and
    the words that count them. It names no word for COR1, as the build's names none: the run script fills that in."""
    def make():
        import s1a_run
        import test_s2_3_host as H9
        once("the sets are built", H9.prepared)
        name, p = st.set_name(step, index), plan(step, index)
        exp = json.loads(s1a_run.STAGES[name]["expected"].read_text())
        par = list(exp["params"])
        for k, v in ((7, len(p["states"])), (16, len(p["reads"])), (18, len(p["entries"])), (19, p["may_write"]), (20, p["writes"])):
            par[k] = f"{v:08x}"
        return dict(exp, params=par, list=[f"{w:08x}" for w in s2_2_shares.list_words(p["reads"])], acc=[f"{w:08x}" for w in p["acc"]],
                    wblk=[f"{w:08x}" for w in p["wblk"]], records=p["records"], result_words=p["result_words"],
                    console=["SM10 start", "SM10 end status=00000001 records=%08x anomalies=00000000 words=%08x" % (p["records"], p["result_words"])])
    return once(("the set of the made-up bram_b", step, index), make)


def run_board(step: int, index: int, out: Path | None = None, fault: str = "", exp: dict | None = None, shows=None, checked: bool = True, env: dict | None = None, **quirks):
    """A run through the run script, on the pretend board, over the made-up device."""
    import zlib
    import s1a_run
    import test_s2_2_host as H8
    import test_s4_host as H
    name = st.set_name(step, index)
    exp = s1a_run.with_cor1(name, the_set(step, index), known(step)) if exp is None else exp
    out = Path(scratch_dirs.mkdtemp(prefix="smoutbramw_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    for what, made in (("list", s1a_run.list_bytes), ("acc", s1a_run.acc_bytes), ("wblk", s1a_run.wblk_bytes)):
        (out / f"{what}.bin").write_bytes(made(exp))
    exp = dict(exp, **{f"{what}_file": str(out / f"{what}.bin") for what in ("list", "acc", "wblk")})
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbbramw_"))
    (tmp / "hmap.txt").write_text(map_text(shows))
    (tmp / "hcheck.txt").write_text(check_text())
    pl = s1a_run.pl_file(exp).read_bytes()
    quirks.setdefault("pl_id", ID)
    quirks.setdefault("frames", background())
    u = H.Board10(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "bram_b", "SM_BRAM": f"{HALVES} {WORDS}", "SM_HMAP": str(tmp / "hmap.txt"),
                                                         **({"SM_HCHECK": str(tmp / "hcheck.txt")} if checked else {}), **(env or {})},
                  **H8.device(census(), plan(step, index)["reads"]), **quirks)
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(step), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          "brmw%05x.bin" % (zlib.crc32(name.encode()) & 0xFFFFF), name)
    return rec, u, out


def good_run(step: int, index: int) -> Path:
    """A stored run of the pretend board that went through, made once and copied by whoever needs it."""
    def make():
        rec, _, out = run_board(step, index)
        assert (rec["verdict"], rec["problems"]) == ("PASS", []), rec["problems"]
        return out
    return once(("a stored run of the made-up bram_b", step, index), make)
