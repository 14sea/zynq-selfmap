"""What the tests of BRAM.5 to BRAM.10 share: the made-up device of tests/bram_made_up.py, and the design bram_b on
the twin.

The device is the one the tests of bram_a have. The design is made small — twelve memories of eight words of 18 bits,
three of each width of port B — and its cells are put where a test says. By default two halves, 2 s and 2 s + 1, share
the places that site s of the made-up bram_a has: a column of one row, six of its seven frames, six words — a word of
36 bits of the site the words of 18 at the same address of its two halves, the lower half first. There are no check bits unless a test asks for them: the board showed none in block
type 1 (docs/bram_plan.md, section 19). Nothing here says the device is so, and no program under test is given any of
it."""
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
import bram_decode as dea  # noqa: E402
import bram_made_up as MA  # noqa: E402
import bramb_decode as dec  # noqa: E402
import bramb_judge  # noqa: E402
import bramb_states as st  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_3_judge  # noqa: E402
import s2_3_states as st9  # noqa: E402
import scratch_dirs  # noqa: E402
import test_prober_s2_2 as T8  # noqa: E402
from bram_made_up import CHECK_WORD, CHECKS, CTL0, READS_A_RUN, ROWS, TEN_WORDS, background, census, device, mix  # noqa: E402,F401
from s2_5_made_up import once  # noqa: E402,F401
from test_prober_s1b0 import FRAMES as KNOWN_FRAMES, TWIN  # noqa: E402

DESIGN = json.loads(st.DESIGN.read_text())
ID = int(DESIGN["id"], 16)
HALVES, WORDS, WIDTH = 12, 8, 18                          # the made-up design: twelve memories of eight words
A_SITE = 2 * WORDS * WIDTH                                # the cells of the two halves of a site: as many as a memory of the made-up bram_a has


def at(n: int) -> tuple[int, int, int]:
    """Where cell n shows in the made-up device: (frame address, word, bit)."""
    half, index, bit = n >> 15, n >> 5 & 1023, n & 31
    site = half // 2
    mixed = ((index * 2 * WIDTH + (half % 2) * WIDTH + bit) * 53 + 7) % A_SITE      # one to one; where the made-up bram_a has bit 18 x (half % 2) + bit of that address
    frame, slot = mixed % 6, mixed // 6
    return ROWS[site // 3][1] + ((2 + site % 3) << 7) + frame, 10 + slot // 8, 3 * (slot % 8) + 1


def numbers() -> list[int]:
    return [h << 15 | i << 5 | b for h in range(HALVES) for i in range(WORDS) for b in range(WIDTH)]


def places(moved: dict | None = None, inverted=(), without=(), checks: bool = False) -> list[tuple[int, int, int, int, list[int]]]:
    """What shows: (frame address, word, bit, inverted, the cells it hangs on). `moved`: {cell: place}; `inverted`: cells
    shown inverted; `without`: cells that show nowhere; `checks`: with made-up check bits, each the sum of many cells of
    its frame."""
    moved = moved or {}
    out = [(*moved.get(n, at(n)), int(n in inverted), [n]) for n in numbers() if n not in without]
    if checks:
        by_frame: dict[int, list[int]] = {}
        for far, _, _, _, of in out:
            by_frame.setdefault(far, []).append(of[0])
        for far, its in sorted(by_frame.items()):
            for b in range(CHECKS):
                of = [n for n in its if mix(n) >> b & 1]
                if len(of) % 2 == 0 and of:
                    of.pop()
                if of:
                    out.append((far, CHECK_WORD, b, 0, of))
    return out


def design(**more) -> dict:
    """The design as the made-up device has it: its description, with fewer memories of fewer words."""
    ram = dict(DESIGN["ram"], words=WORDS, halves=DESIGN["ram"]["halves"][:HALVES])
    return dict(DESIGN, ram=ram, **more)


def known_for(step: int, index: int, reads_a_run: int | None = READS_A_RUN, **more) -> dict:
    known = dict(design(), census=census(), bram_run=st.kind_of(step, index), **more)
    if reads_a_run is not None:
        known["reads_a_run"] = reads_a_run
    return known


CANDIDATES = {"frames_with_candidates": sorted({f"{far:#010x}" for far, *_ in places()})}


def q_words() -> dict:
    """Words for BRAM.10 over the made-up device: made up as well — two cells in each of some words, and a cell more
    in a few. What they are for is the chain's to test; here they are words."""
    q = [[h, (3 * h + 1) % WORDS, 1 << (h % 16) | 1 << ((h + 5) % 16)] for h in range(HALVES)]
    more = [[h, (3 * h + 1) % WORDS, q[h][2] | 1 << 17] for h in range(0, HALVES, 4)]
    return dict(CANDIDATES, q=q, more=more)


def known(step: int, index: int, **more) -> dict:
    given = {} if "candidates" in more or step in (6, 8) else {"candidates": q_words() if step == 10 else CANDIDATES}
    return known_for(step, index, **given, **more)


def map_text(shows=None) -> str:
    if shows is None:
        return once("the map of bram_b as text", lambda: map_text(places()))
    return "".join(f"{far:x} {w} {b} {inv} {len(of)} {' '.join(map(str, of))}\n" for far, w, b, inv, of in shows)


def params(n_list: int, n_states: int, n_acc: int, may_write: int, **over) -> list[int]:
    w = MA.params(n_list, n_states, n_acc, may_write, **over)
    if "w26" not in over:
        w[26] = ID
    return w


class Run:
    """One run of stage 9 on the twin with the design bram_b behind the offsets."""

    def __init__(self, p: dict, k: dict, fault: str = "", shows=None, halves: int = HALVES, words: int = WORDS, frames: dict | None = None, entries=None,
                 checked: bool = False, **over) -> None:
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smtwinbramb_"))
        self.reads, self.entries = p["reads"], p["entries"] if entries is None else entries
        self.list, self.acc = s2_2_shares.list_words(self.reads), st9.acc_words(self.entries, k)
        self.params = params(len(self.list), len(p["states"]), len(self.entries), p["may_write"], **over)
        every = dict(KNOWN_FRAMES); every.update(background()); every.update(frames or {})
        (tmp / "frames.txt").write_text("\n".join(" ".join(f"{x:x}" for x in [far] + ws) for far, ws in every.items()) + "\n")
        (tmp / "params.txt").write_text("\n".join(f"{x:x}" for x in self.params) + "\n")
        (tmp / "list.txt").write_text("\n".join(f"{x:x}" for x in self.list) + "\n")
        (tmp / "acc.txt").write_text("\n".join(f"{x:x}" for x in self.acc) + "\n")
        (tmp / "hmap.txt").write_text(map_text(shows))
        env = {n: v for n, v in os.environ.items() if not n.startswith("SM_")}
        succ, shown = device()
        env.update(SM_DESIGN="bram_b", SM_BRAM=f"{halves} {words}", SM_HMAP=str(tmp / "hmap.txt"), SM_DIRTY="1", SM_FAR_RULE="skip",
                   SM_SUCC=",".join(f"{a:x}:{b:x}" for a, b in succ.items()), SM_SHOWS=",".join(f"{a:x}:{b:x}" for a, b in shown.items()),
                   SM_LIST=str(tmp / "list.txt"), SM_ACC=str(tmp / "acc.txt"))
        if fault:
            env["SM_FAULT"] = fault
        if checked:                                           # the device has the made-up check: bit 5 goes by it
            (tmp / "hcheck.txt").write_text(check_text())
            env["SM_HCHECK"] = str(tmp / "hcheck.txt")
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
    return bramb_judge.judge(r.words if words is None else words, k, s2_3_judge.planned_words(r.params, p["reads"], p["entries"], k))


def table_of(shows=None, design_of=None, index_of=None):
    """The table a made-up device would give: for each cell that one place shows alone, that place."""
    from array import array
    shows = places() if shows is None else shows
    d = design() if design_of is None else design_of
    index_of = dec.index_of if index_of is None else index_of
    n = len(d["ram"].get("halves", d["ram"].get("sites"))) * d["ram"]["words"] * d["ram"]["width"]
    out = array("q", [dec.NO_PLACE]) * n
    for far, w, b, inv, of in shows:
        if len(of) == 1:
            out[index_of(d, of[0])] = dec.packed(far, 32 * w + b, inv)
    return out


def bram_a() -> dict:
    """What the chains of bram_b are given of bram_a: its description and its table, of the made-up device."""
    return {"design": MA.design(), "table": table_of(MA.places(checks=False), MA.design(), dea.index_of)}


def check_columns() -> list[int | None]:
    """A made-up check of a frame's content, as host/check_word.py has the device's: a number of thirteen bits for each
    place of a frame but the thirteen of the check itself. Made so that a frame of the memories with every cell zero —
    it holds the ten words — has not the check its content gives, and two cells make it good."""
    out: list[int | None] = [(mix(at) & 0x1FFF) or 1 for at in range(32 * 101)]
    ten = [32 * w + 17 for w in TEN_WORDS]
    two = out[32 * 10 + 1] ^ out[32 * 11 + 4]                         # the places of two cells of every frame with cells
    out[ten[-1]] = two
    for at in ten[:-1]:
        out[ten[-1]] ^= out[at]
    for b in range(CHECKS):
        out[32 * CHECK_WORD + b] = None
    return out


def check():
    import check_word
    return check_word.Check({"word": CHECK_WORD, "bits": CHECKS, "columns": [None if c is None else f"{c:#06x}" for c in check_columns()]})


def check_text() -> str:
    """The same for the twin (SM_HCHECK): the thirteen bits of the check are each their own number."""
    cols = check_columns()
    return "\n".join(f"{1 << (at - 32 * CHECK_WORD) if c is None else c:x}" for at, c in enumerate(cols)) + "\n"


def prepared() -> None:
    MA.prepared()


def run_board(name: str, out: Path, k: dict, shows=None, fault: str = "", exp: dict | None = None, halves: int = HALVES, words: int = WORDS, dna: str | None = None,
              checked: bool = True, **quirks):
    """A run of a set of BRAM.6 to BRAM.10 through the run script, on the pretend board, over the made-up device. `k`:
    what is known of the device for this run, the run's name with it. `checked`: the device has the made-up check."""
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
    tmp = Path(scratch_dirs.mkdtemp(prefix="smbbramb_"))
    (tmp / "hmap.txt").write_text(map_text(shows))
    (tmp / "hcheck.txt").write_text(check_text())
    quirks.setdefault("pl_id", ID)
    quirks.setdefault("frames", background())
    u = H9.Board9(fault, far_rule="skip", cells=[], env={"SM_DESIGN": "bram_b", "SM_BRAM": f"{halves} {words}", "SM_HMAP": str(tmp / "hmap.txt"),
                                                         **({"SM_HCHECK": str(tmp / "hcheck.txt")} if checked else {}), **({"SM_DNA": dna} if dna else {})},
                  **H8.device(k["census"], reads), **quirks)
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), k, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          "brmb%05x.bin" % (zlib.crc32(name.encode()) & 0xFFFFF), name)
    return rec, u, out
