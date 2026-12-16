"""What the tests of S5.5 share: the design s2b on the twin, on the device as S2.5 stored it.

Nothing of the device is made up here: the frames are those S2.5 read with the design as loaded, the cells lie where its
map has them, the addresses follow one another as the census says. What is a model is how the twin takes a write
(prober/twin_hal.c): the frame written is kept, and a place of a cell sets the cell."""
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
import scratch_dirs  # noqa: E402
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s2_5_states as s25  # noqa: E402
import s5_5_judge as J  # noqa: E402
import s5_5_states as st  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from test_prober_s1b0 import DATA, FARBLK, REC, TWIN  # noqa: E402,F401

DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
MAP = json.loads(st.RAM_MAP.read_text())
ENTRIES = st.entries_of(MAP, len(DESIGN["ram"]["sites"]))
LAY = s2_2_shares.layout(CENSUS)
WORDS = [w for site in s25.loaded(DESIGN) for w in site]
FRAME = 101
_memo: dict = {}


def once(name, make):
    if name not in _memo:
        _memo[name] = make()
    return _memo[name]


def plan(k: int) -> dict:
    return once(("plan", k), lambda: st.plan(k, DESIGN, CENSUS, MAP))


def known(k: int = 0) -> dict:
    """What the run script gives the judge of run k."""
    return once(("known", k), lambda: s1a_run.known_for(st.set_name(k)))


def the_set(k: int) -> dict:
    def make():
        H9.prepared()
        return s1a_run.set_of(st.set_name(k))
    return once(("set", k), make)


def succ(reads) -> str:
    """The census for the twin: which address follows which where it is not the next number — at the frames a run reads and
    the few after them, since the twin's table is short."""
    near = {far + j for far, n in reads for j in range(n + 3)}
    follows = {far: s2_2_shares.register_after(LAY, far, 0) for far in LAY["block0"] if far in near}
    return ",".join(f"{a:x}:{b:x}" for a, b in sorted(follows.items()) if b is not None and b != a + 1)


def files(tmp: Path, reads, words=None, places=None, frames: dict | None = None) -> dict:
    """The device as files for the twin, and the environment that names them. `frames`: frames that are other than stored."""
    (tmp / "binit.txt").write_text("".join(f"{w:x}\n" for w in (WORDS if words is None else words)))
    (tmp / "bmap.txt").write_text("".join("%d %d %d %x %d %d %d\n" % c for c in (
        [(e["site"], e["ram_address"], e["memory"], e["address"], e["word"], e["bit"], int(e["inverted"])) for e in ENTRIES] if places is None else places)))
    stored = known()["as_loaded_in_s2_5"]["frames"]
    held = {far: stored[far] for far in [int(the_set(0)["params"][5], 16)] + [far + j for far, n in reads for j in range(n)]}     # the reference frame first
    held.update(frames or {})
    (tmp / "frames.txt").write_text("\n".join(" ".join(f"{x:x}" for x in [far, *ws]) for far, ws in held.items()) + "\n")
    return {"SM_DESIGN": "s2b", "SM_BINIT": str(tmp / "binit.txt"), "SM_BMAP": str(tmp / "bmap.txt"), "SM_SUCC": succ(reads), "SM_FAR_RULE": "skip",
            "SM_DIRTY": "1", "SM_CREG": "cor1:0"}


class Run:
    """Run k on the twin, from its set as the run script gives it; `exp` another set, `bit5` the twin's rule for bit 5."""

    def __init__(self, k: int, fault: str = "", exp: dict | None = None, bit5: bool = True, env: dict | None = None, **device) -> None:
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smtwin55_"))
        self.exp = the_set(k) if exp is None else exp
        full = {name: v for name, v in os.environ.items() if not name.startswith("SM_")}
        full.update(files(tmp, plan(k)["reads"], **device))
        for name, var in (("params", None), ("list", "SM_LIST"), ("acc", "SM_ACC"), ("wblk", "SM_WBLK")):
            (tmp / f"{name}.txt").write_text("\n".join(self.exp[name]) + "\n")
            if var:
                full[var] = str(tmp / f"{name}.txt")
        if fault:
            full["SM_FAULT"] = fault
        if bit5:
            full["SM_BIT5"] = "rule"
        full.update(env or {})
        done = subprocess.run([str(TWIN), "run", str(tmp / "frames.txt"), str(tmp / "params.txt"), str(tmp / "result.bin")], capture_output=True, text=True, env=full, timeout=120)
        if done.returncode:
            raise AssertionError(f"the twin ended with {done.returncode}: {done.stderr[-300:]}")
        raw = (tmp / "result.bin").read_bytes()
        self.words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
        lines = [line.split() for line in done.stdout.splitlines()]
        self.violations = [" ".join(e) for e in lines if e[0] == "VIOLATION"]
        self.written = [int(e[2][4:], 16) for e in lines if e[0] == "WRITE"]
        self.hb = self.words[7]

    def at(self, record: int, word: int = 0) -> int:
        """Where a word of a record lies in the result."""
        return self.hb + record * REC + word


def judged(k: int, r: Run, words=None, kn: dict | None = None) -> dict:
    return J.judge_run(r.words if words is None else words, known(k) if kn is None else kn, s1a_run.planned_words(r.exp), k)


def clean(k: int) -> tuple[Run, dict]:
    def make():
        r = Run(k)
        return r, judged(k, r)
    return once(("clean", k), make)


def run55(k: int, fault: str = "", out: Path | None = None, bit5: bool = True, env: dict | None = None, **quirks):
    """Run k through the run script, on the pretend board, with the device as S2.5 stored it."""
    import zlib
    import test_s4_host as H
    exp, name = the_set(k), st.set_name(k)
    out = Path(scratch_dirs.mkdtemp(prefix="smout55_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    for what, made in (("list", s1a_run.list_bytes), ("acc", s1a_run.acc_bytes), ("wblk", s1a_run.wblk_bytes)):
        (out / f"{what}.bin").write_bytes(made(exp))
    exp = dict(exp, **{f"{what}_file": str(out / f"{what}.bin") for what in ("list", "acc", "wblk")})
    tmp = Path(scratch_dirs.mkdtemp(prefix="smb55_"))
    told = {**files(tmp, plan(k)["reads"]), **({"SM_BIT5": "rule"} if bit5 else {}), **(env or {})}
    frames = {int(line.split()[0], 16): [int(x, 16) for x in line.split()[1:]] for line in (tmp / "frames.txt").read_text().splitlines()}
    pl = s1a_run.pl_file(exp).read_bytes()
    quirks.setdefault("pl_id", int(DESIGN["id"], 16))
    u = H.Board10(fault, far_rule="skip", cells=[], env=told, frames=frames, **quirks)
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(k), len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}", f"s550000{k}.bin", name)
    return rec, u, out


def good_run(k: int) -> Path:
    """A stored run of the pretend board that went through, made once and copied by whoever needs it."""
    def make():
        rec, _, out = run55(k)
        assert (rec["verdict"], rec["problems"]) == ("PASS", []), rec["problems"]
        return out
    return once(("stored", k), make)
