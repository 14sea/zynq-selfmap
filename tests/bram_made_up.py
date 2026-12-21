"""What the tests of the stage BRAM share: the made-up device, and the design bram_a on the twin.

The made-up device is the one of the stage-8 tests (test_prober_s2_2: 55 frames of block type 0 in six columns) with a
block type 1 after it: two rows of five columns of seven frames. The design is made small — six memories of eight
words — and its cells are put where a test says. By default a memory lies in one column of one row, its cells mixed
over six of the seven frames and six words; in the frames of the memories word 50 holds check bits, made up: each the
sum, without carry, of many cells of its own frame — the thing the contents of words are for. The columns of the
memories hold the ten words the board showed under a design without a block RAM. Nothing here says the device is so,
and no program under test is given any of it."""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import bram_judge  # noqa: E402
import bram_states as st  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
from s2_5_made_up import once  # noqa: E402,F401
from test_prober_s1b0 import FRAMES as KNOWN_FRAMES, TWIN  # noqa: E402

DESIGN = json.loads(st.DESIGN.read_text())
ID = int(DESIGN["id"], 16)
SITES, WORDS, WIDTH = 6, 8, 36                            # the made-up design: six memories of eight words
FRAMES_A_COLUMN, COLUMNS_A_ROW = 7, 5
ROWS = (("top", 0x00800000), ("bottom", 0x00C00000))      # the two rows of block type 1, as the census names them
NAMED_AFTER = 0x01000000
LO, HI, REF = T8.LO, 0x00C00206, T8.REF
CHECK_WORD, CHECKS = 50, 13                               # where the made-up check bits of a frame lie, and how many
TEN_WORDS = (4, 14, 24, 34, 44, 55, 65, 75, 85, 95)
READS_A_RUN = 12
CTL0 = "0x00000501"


def census() -> dict:
    """The made-up device as a census has it: block type 0 as the stage-8 tests have it, then block type 1."""
    entries = [e for e in T8.census()["entries"] if e["block_type"] == 0]
    for half, base in ROWS:
        entries += [{"far": f"{base + (c << 7) + m:#010x}", "block_type": 1, "half": half, "row": 0, "column": c, "minor": m}
                    for c in range(COLUMNS_A_ROW) for m in range(FRAMES_A_COLUMN)]
    entries.append({"far": f"{NAMED_AFTER:#010x}", "block_type": 2, "half": "top", "row": 0, "column": 0, "minor": 0})
    last = [f"{base + ((COLUMNS_A_ROW - 1) << 7) + FRAMES_A_COLUMN - 1:#010x}" for _, base in ROWS]
    return {"entries": entries, "rows": T8.census()["rows"] + [{"last": far, "ended_by": "the register stood still"} for far in last]}


def device() -> tuple[dict, dict]:
    """The same device for the twin: which address follows which where it is not the next number, and what the
    register shows at the places that have no address of their own."""
    lay = s2_2_shares.layout(census())
    shows = lay["shows"]
    ident = lambda at: shows[at] if at == lay["place"].get(shows[at]) else 0xFFF00000 + at   # noqa: E731
    succ = {ident(at): ident(at + 1) for at in range(len(shows) - 1) if ident(at + 1) != ident(at) + 1}
    return succ, {ident(at): shows[at] for at in range(len(shows)) if ident(at) != shows[at]}


def background() -> dict[int, list[int]]:
    """What the frames of block type 1 hold where no cell shows: the columns 2 to 4 the ten words, the others nothing."""
    ten = [0x00020000 if w in TEN_WORDS else 0 for w in range(101)]
    return {base + (c << 7) + m: list(ten) for _, base in ROWS for c in range(2, COLUMNS_A_ROW) for m in range(FRAMES_A_COLUMN)}


def at(n: int) -> tuple[int, int, int]:
    """Where cell n shows in the made-up device: (frame address, word, bit)."""
    site, index, bit = n >> 16, n >> 6 & 1023, n & 63
    mixed = ((index * WIDTH + bit) * 53 + 7) % (WORDS * WIDTH)       # one to one, and in no order of the design's
    frame, slot = mixed % 6, mixed // 6
    return ROWS[site // 3][1] + ((2 + site % 3) << 7) + frame, 10 + slot // 8, 3 * (slot % 8) + 1


def numbers() -> list[int]:
    return [s << 16 | i << 6 | b for s in range(SITES) for i in range(WORDS) for b in range(WIDTH)]


def mix(x: int) -> int:
    x = (x * 0x9E3779B1 + 0x7F4A7C15) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x85EBCA6B) & 0xFFFFFFFF
    return x ^ x >> 13


def places(moved: dict | None = None, inverted=(), without=(), checks: bool = True) -> list[tuple[int, int, int, int, list[int]]]:
    """What shows: (frame address, word, bit, inverted, the cells it hangs on). `moved`: {cell: place}; `inverted`: cells
    shown inverted; `without`: cells that show nowhere."""
    moved = moved or {}
    out = [(*moved.get(n, at(n)), int(n in inverted), [n]) for n in numbers() if n not in without]
    if checks:
        by_frame: dict[int, list[int]] = {}
        for far, _, _, _, of in out:
            by_frame.setdefault(far, []).append(of[0])
        for far, its in sorted(by_frame.items()):
            for b in range(CHECKS):
                of = [n for n in its if mix(n) >> b & 1]
                if b < CHECKS - 1 and len(of) % 2 == 0:    # all but the last hang on an odd number: they follow zero and one as a cell does
                    if not of:
                        continue
                    of.pop()
                elif b == CHECKS - 1 and len(of) % 2:
                    of.pop()
                if of:                                     # a place that hangs on nothing is no place
                    out.append((far, CHECK_WORD, b, 0, of))
    return out


def design(**more) -> dict:
    """The design as the made-up device has it: its description, with fewer memories of fewer words."""
    ram = dict(DESIGN["ram"], words=WORDS, sites=DESIGN["ram"]["sites"][:SITES])
    return dict(DESIGN, ram=ram, **more)


def known_for(step: int, index: int, reads_a_run: int | None = READS_A_RUN, **more) -> dict:
    known = dict(design(), census=census(), bram_run=st.kind_of(step, index), **more)
    if reads_a_run is not None:
        known["reads_a_run"] = reads_a_run
    return known


CANDIDATES = {"frames_with_candidates": sorted({f"{far:#010x}" for far, *_ in places()})}


def known(step: int, index: int, **more) -> dict:
    return known_for(step, index, **({"candidates": CANDIDATES} if step in (2, 4) and "candidates" not in more else {}), **more)


def map_text(shows=None) -> str:
    if shows is None:
        return once("the map of bram_a as text", lambda: map_text(places()))
    return "".join(f"{far:x} {w} {b} {inv} {len(of)} {' '.join(map(str, of))}\n" for far, w, b, inv, of in shows)


def params(n_list: int, n_states: int, n_acc: int, may_write: int, **over) -> list[int]:
    w = [0] * 32
    w[0:10] = [0x31504D53, 1, 9, LO, HI, REF, 0, n_states, 0, 1000]
    w[15] = 2 << 8                                    # the wait that touches no memory
    w[16] = n_list
    w[18], w[19] = n_acc, may_write
    w[24], w[25], w[26] = T8.PL, T8.PL + 0x1F, ID
    w[28:32] = T8.SLCR_WORDS
    for k, v in over.items():
        w[int(k[1:])] = v                             # w7=..., w19=...: a word of the block by its number
    return w


class Run:
    """One run of stage 9 on the twin with the design bram_a behind the offsets."""

    def __init__(self, p: dict, k: dict, fault: str = "", shows=None, sites: int = SITES, words: int = WORDS, frames: dict | None = None, entries=None, **over) -> None:
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smtwinbram_"))
        self.reads, self.entries = p["reads"], p["entries"] if entries is None else entries
        self.list, self.acc = s2_2_shares.list_words(self.reads), st9.acc_words(self.entries, k)
        self.params = params(len(self.list), len(p["states"]), len(self.entries), p["may_write"], **over)
        every = dict(KNOWN_FRAMES); every.update(background()); every.update(frames or {})
        (tmp / "frames.txt").write_text("\n".join(" ".join(f"{x:x}" for x in [far] + ws) for far, ws in every.items()) + "\n")
        (tmp / "params.txt").write_text("\n".join(f"{x:x}" for x in self.params) + "\n")
        (tmp / "list.txt").write_text("\n".join(f"{x:x}" for x in self.list) + "\n")
        (tmp / "acc.txt").write_text("\n".join(f"{x:x}" for x in self.acc) + "\n")
        (tmp / "gmap.txt").write_text(map_text(shows))
        env = {n: v for n, v in os.environ.items() if not n.startswith("SM_")}
        succ, shown = device()
        env.update(SM_DESIGN="bram_a", SM_BRAM=f"{sites} {words}", SM_GMAP=str(tmp / "gmap.txt"), SM_DIRTY="1", SM_FAR_RULE="skip",
                   SM_SUCC=",".join(f"{a:x}:{b:x}" for a, b in succ.items()), SM_SHOWS=",".join(f"{a:x}:{b:x}" for a, b in shown.items()),
                   SM_LIST=str(tmp / "list.txt"), SM_ACC=str(tmp / "acc.txt"))
        if fault:
            env["SM_FAULT"] = fault
        out = subprocess.run([str(TWIN), "run", str(tmp / "frames.txt"), str(tmp / "params.txt"), str(tmp / "result.bin")],
                             check=True, capture_output=True, text=True, env=env, timeout=120).stdout
        self.lines = [line.split() for line in out.splitlines()]
        raw = (tmp / "result.bin").read_bytes()
        self.words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        self.rc = int([e for e in self.lines if e[0] == "RC"][0][1], 16)
        self.violations = [" ".join(e) for e in self.lines if e[0] == "VIOLATION"]
        self.accesses = [(e[0], int(e[1], 16), int(e[2], 16)) for e in self.lines if e[0] in ("R", "W")]
        self.status = self.words[2]

    def pl_accesses(self) -> list[tuple[int, bool, int]]:
        return [(a, kind == "W", v) for kind, a, v in self.accesses if T8.PL <= a < T8.PL + 0x1000]


def twin(step: int, index: int = 0, k: dict | None = None, **more) -> tuple[dict, Run, dict]:
    """One run on the twin: the plan made as the host makes it, what the prober did with it, and what was known."""
    k = known(step, index) if k is None else k
    p = st.plan(st.kind_of(step, index), None, k, k["census"], k.get("candidates"))
    return p, Run(p, k, **more), k


def judged(p: dict, r: Run, k: dict, words=None) -> dict:
    return bram_judge.judge(r.words if words is None else words, k, s2_3_judge.planned_words(r.params, p["reads"], p["entries"], k))


def prepared() -> None:
    """The sets are written by the image's tests, and the bitstream staged by them."""
    import test_s2_3_host as H9
    once("the sets and the designs", H9.prepared)


def run_board(name: str, out: Path, k: dict, shows=None, fault: str = "", exp: dict | None = None, sites: int = SITES, words: int = WORDS, dna: str | None = None,
              **quirks):
    """A run of a set of the stage through the run script, on the pretend board, over the made-up device. `k`: what is
    known of the device for this run, the run's name with it."""
    import zlib
    import s1a_run
    import test_s2_2_host as H8
    import test_s2_3_host as H9
    prepared()
    exp = s1a_run.with_plan(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()) if exp is None else exp, None, k)
    reads = [(int(w, 16) & 0x0FFFFFFF, int(w, 16) >> 28) for w in exp["list"]]
    out.mkdir(parents=True, exist_ok=True)
    (out / "list.bin").write_bytes(s1a_run.list_bytes(exp))
    (out / "acc.bin").write_bytes(s1a_run.acc_bytes(exp))
    exp = dict(exp, list_file=str(out / "list.bin"), acc_file=str(out / "acc.bin"))
    pl = s1a_run.pl_file(exp).read_bytes()
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbbram_"))
    (tmp / "gmap.txt").write_text(map_text(shows))
    quirks.setdefault("pl_id", ID)
    quirks.setdefault("frames", background())
    u = H9.Board9(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "bram_a", "SM_BRAM": f"{sites} {words}", "SM_GMAP": str(tmp / "gmap.txt"),
                                                         **({"SM_DNA": dna} if dna else {})},
                  **H8.device(k["census"], reads), **quirks)
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), k, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          "bram%05x.bin" % (zlib.crc32(name.encode()) & 0xFFFFF), name)
    return rec, u, out
