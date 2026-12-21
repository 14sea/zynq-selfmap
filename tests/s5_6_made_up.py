"""What the tests of S5.6 share: a device for the twin whose 64 LUTs hang on nets that are drawn here, and are not s5b's.

The frames are those S5.3 stored, in which the cells of the 64 LUTs — where S5.2's table has them — hold a member of
s5b, with the check bits of each frame made to fit by the map of the check bits; the addresses follow one another as
the census says. What is made up is what hangs on what (`drawn`), and how the twin takes a write (prober/twin_hal.c):
the frame written is kept, and a place of a cell sets the cell.

**No test of the finding gives a program the nets it is to find**: they go to the twin, as a file, and are held
against what comes back."""
from __future__ import annotations

import json
import os
import random
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
sys.path.insert(0, str(ROOT / "tests"))
import scratch_dirs  # noqa: E402
import check_word  # noqa: E402
import s1a_run  # noqa: E402
import s2_2_shares  # noqa: E402
import s5_4_judge  # noqa: E402
import s5_6_judge as J  # noqa: E402
import s5_6_states as st  # noqa: E402
import test_s2_3_host as H9  # noqa: E402
from s5_5_made_up import succ  # noqa: E402
from test_prober_s1b0 import DATA, FARBLK, REC, TWIN  # noqa: E402,F401

DESIGN = json.loads(st.DESIGN.read_text())
CENSUS = json.loads(s2_2_shares.CENSUS.read_text())
TABLE = json.loads(st.TABLE.read_text())
ENTRIES = st.entries_of(DESIGN, TABLE)
FRAME = 101
DNA = 0x12B4C6D8E0F1A35                                   # the made-up die's number: 57 bits
_memo: dict = {}


def once(name, make):
    if name not in _memo:
        _memo[name] = make()
    return _memo[name]


def drawn(seed: int, on_luts: float = 0.3, elsewhere: float = 0.1) -> list[list[tuple]]:
    """Nets drawn anew: for each of the 64 LUTs its six inputs, each ("l", x) the output of a LUT before it in an order
    drawn first, or ("r", i) a bit of the register — its own number's, or now and then another's."""
    rng = random.Random(seed)
    order = list(range(st.LUTS))
    rng.shuffle(order)
    pins: list[list[tuple]] = [[("r", j) for j in range(st.INPUTS)] for _ in range(st.LUTS)]
    for n, y in enumerate(order):
        for j in range(st.INPUTS):
            if n and rng.random() < on_luts:
                pins[y][j] = ("l", order[rng.randrange(n)])
            elif rng.random() < elsewhere:
                pins[y][j] = ("r", rng.randrange(st.INPUTS))
    return pins


NETS = once("nets", lambda: drawn(56))                    # the device of most tests


def gives(pins: list[list[tuple]], words, address: int) -> int:
    """The 64 outputs of the made-up device, as one number: bit y from LUT y. An input on nothing reads zero."""
    out: dict[int, int] = {}
    while len(out) < st.LUTS:
        ready = [y for y in range(st.LUTS) if y not in out and all(p[1] in out for p in pins[y] if p[0] == "l")]
        if not ready:
            raise ValueError("the nets go round")
        for y in ready:
            at = sum((out[p[1]] if p[0] == "l" else address >> p[1] & 1 if p[0] == "r" else 0) << j for j, p in enumerate(pins[y]))
            out[y] = words[y] >> at & 1
    return sum(out[y] << y for y in range(st.LUTS))


def edges(pins: list[list[tuple]]) -> list[tuple[int, int, int]]:
    """(the LUT that drives, the LUT driven, the input) for every input that hangs on a LUT."""
    return sorted((p[1], y, j) for y in range(st.LUTS) for j, p in enumerate(pins[y]) if p[0] == "l")


def as_graph(pins: list[list[tuple]]) -> list[list[dict | None]]:
    """The nets in the form the finding writes a graph in."""
    return [[{"lut": p[1]} if p[0] == "l" else {"register": p[1]} if p[0] == "r" else None for p in six] for six in pins]


def plan(name: str) -> dict:
    def make():
        if name in [st.set_of(m) for m in st.MEMBERS]:
            return st.plan_as_loaded(name[len("s5_6_"):], DESIGN, CENSUS, TABLE)
        return st.plan(int(name[len("s5_6r"):]), DESIGN, CENSUS, TABLE)
    return once(("plan", name), make)


def the_set(name: str) -> dict:
    def make():
        once("prepared", H9.prepared)                        # the sets are built once for all thirty
        if "s5_6_part_1" not in s1a_run.STAGES[name]:
            return s1a_run.set_of(name)
        # a set of part 2: the run script makes none before part 1 is stored; here it is given what a set of part 1 is given
        return s1a_run.with_cor1(name, json.loads(s1a_run.STAGES[name]["expected"].read_text()), s1a_run.known_for(st.set_of("p0")))
    return once(("set", name), make)


def as_loaded(member: str) -> dict[int, list[int]]:
    """Every frame of block type 0 as the made-up device has it with a member loaded: S5.3's, the cells of the 64 LUTs
    holding the member, the check bits of each frame fitted to its content."""
    def make():
        check = check_word.Check(json.loads(check_word.MAP.read_text()))
        words = st.contents(member)
        frames = {far: list(f) for far, f in s5_4_judge.stored_as_loaded(s5_4_judge.READ_IN)["frames"].items()}
        for e in ENTRIES:
            f = frames[e["address"]]
            f[e["word"]] = f[e["word"]] & ~(1 << e["bit"]) | ((words[e["lut"]] >> e["lut_address"] & 1) ^ int(e["inverted"])) << e["bit"]
        for far in {e["address"] for e in ENTRIES}:
            frames[far][check.word] ^= check.syndrome(frames[far])
        return frames
    return once(("loaded", member), make)


def files(tmp: Path, member: str, reads, pins=None, words=None, places=None, frames: dict | None = None, dna: int | None = DNA) -> dict:
    """The device as files for the twin, and the environment that names them. `pins`: what hangs on what (NETS without
    it); `frames`: frames that are other than as loaded; `places`: other lines of the map of the cells."""
    (tmp / "einit.txt").write_text("".join(f"{w:x}\n" for w in (st.contents(member) if words is None else words)))
    (tmp / "emap.txt").write_text("".join("%x %d %d %d 1 %d\n" % c for c in (
        [(e["address"], e["word"], e["bit"], int(e["inverted"]), e["cell"]) for e in ENTRIES] if places is None else places)))
    (tmp / "fnets.txt").write_text("\n".join(" ".join("z" if p[0] == "z" else f"{p[0]}{p[1]}" for p in six) for six in (NETS if pins is None else pins)) + "\n")
    stored = as_loaded(member)
    held = {far: stored[far] for far in [int(the_set(st.set_of(member))["params"][5], 16)] + [far + j for far, n in reads for j in range(n)]}     # the reference frame first
    held.update(frames or {})
    (tmp / "frames.txt").write_text("\n".join(" ".join(f"{x:x}" for x in [far, *ws]) for far, ws in held.items()) + "\n")
    env = {"SM_DESIGN": "s5b", "SM_EINIT": str(tmp / "einit.txt"), "SM_EMAP": str(tmp / "emap.txt"), "SM_FNETS": str(tmp / "fnets.txt"), "SM_SUCC": succ(reads),
           "SM_FAR_RULE": "skip", "SM_DIRTY": "1", "SM_CREG": "cor1:0"}
    return dict(env, SM_DNA=f"{dna:x}") if dna is not None else env


class Run:
    """A set on the twin, from the set as the run script gives it; `exp` another set, `bit5` the twin's rule for bit 5."""

    def __init__(self, name: str, fault: str = "", exp: dict | None = None, bit5: bool = True, env: dict | None = None, **device) -> None:
        subprocess.run(["make", "-s", "-C", str(ROOT / "prober"), "twin"], check=True)
        tmp = Path(scratch_dirs.mkdtemp(prefix="smtwin56_"))
        self.exp = the_set(name) if exp is None else exp
        full = {n: v for n, v in os.environ.items() if not n.startswith("SM_")}
        full.update(files(tmp, plan(name)["member"], plan(name)["reads"], **device))
        for what, var in (("params", None), ("list", "SM_LIST"), ("acc", "SM_ACC"), ("wblk", "SM_WBLK")):
            (tmp / f"{what}.txt").write_text("\n".join(self.exp[what]) + "\n")
            if var and self.exp[what]:
                full[var] = str(tmp / f"{what}.txt")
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


def part_1(member: str, pins=None) -> tuple[Run, dict]:
    """The member as loaded on the made-up device, and the verdict of it."""
    def make():
        name = st.set_of(member)
        r = Run(name, pins=pins)
        return r, J.SETS[name].judge(r.words, s1a_run.known_for(name), s1a_run.planned_words(r.exp))
    return once(("part 1", member, None if pins is None else json.dumps(pins)), make)


def known(name: str, pins=None) -> dict:
    """What the run script gives the judge of a set — for a set of part 2 with what part 1 read on this made-up device,
    which no directory has."""
    def make():
        if name in [st.set_of(m) for m in st.MEMBERS]:
            return s1a_run.known_for(name)
        member = plan(name)["member"]
        first, v0 = part_1("p0", pins)
        mine = part_1(member, pins)[0]
        return dict(s1a_run.known_for(st.set_of(member)), as_loaded_in_part_1={"frames": J.frames_of(mine.words), "from": ["the made-up device"]},
                    in_run_0_of_part_1={"STAT": v0["registers"]["STAT"]["value"], "COR0": v0["registers"]["COR0"]["value"], "DNA": v0["pl"]["dna"]["value"]})
    return once(("known", name, None if pins is None else json.dumps(pins)), make)


def judged(name: str, r: Run, words=None, kn: dict | None = None, pins=None) -> dict:
    return J.SETS[name].judge(r.words if words is None else words, known(name, pins) if kn is None else kn, s1a_run.planned_words(r.exp))


def clean(name: str, pins=None) -> tuple[Run, dict]:
    def make():
        r = Run(name, pins=pins)
        return r, judged(name, r, pins=pins)
    return once(("clean", name, None if pins is None else json.dumps(pins)), make)


def model_tables(pins: list[list[tuple]]) -> tuple[dict, dict]:
    """What the two parts' tables would have of a device with these nets, worked out here and not run: for each member
    the outputs with each bit of the register turned alone, and with each LUT turned over at address 0. What the
    finding is given, and nothing else of the device."""
    as_loaded_, turned = {}, {}
    for member in st.MEMBERS:
        words = list(st.contents(member))
        as_loaded_[member] = [{"register_bit": i, "from": "zero" if start == st.ZERO else "all ones", "address": address, "outputs": f"{gives(pins, words, address):016x}"}
                              for i, start, address in st.turned_alone()]
        turned[member] = []
        for x in range(st.LUTS):
            over = list(words)
            over[x] ^= 1
            turned[member].append({"lut": x, "outputs_turned_over": f"{gives(pins, over, st.ZERO):016x}", "follows": True})
    return as_loaded_, turned


def run56(name: str, fault: str = "", out: Path | None = None, bit5: bool = True, env: dict | None = None, pins=None, kn: dict | None = None, words=None, **quirks):
    """A set through the run script, on the pretend board, with the made-up device."""
    import zlib
    import test_s4_host as H
    exp = the_set(name)
    out = Path(scratch_dirs.mkdtemp(prefix="smout56_")) if out is None else out
    out.mkdir(parents=True, exist_ok=True)
    for what, made in (("list", s1a_run.list_bytes), ("acc", s1a_run.acc_bytes), ("wblk", s1a_run.wblk_bytes)):
        if exp[what]:
            (out / f"{what}.bin").write_bytes(made(exp))
    exp = dict(exp, **{f"{what}_file": str(out / f"{what}.bin") for what in ("list", "acc", "wblk") if exp[what]})
    tmp = Path(scratch_dirs.mkdtemp(prefix="smb56_"))
    told = {**files(tmp, plan(name)["member"], plan(name)["reads"], pins=pins, words=words), **({"SM_BIT5": "rule"} if bit5 else {}), **(env or {})}
    frames = {int(line.split()[0], 16): [int(x, 16) for x in line.split()[1:]] for line in (tmp / "frames.txt").read_text().splitlines()}
    pl = s1a_run.pl_file(exp).read_bytes()
    quirks.setdefault("pl_id", int(DESIGN["id"], 16))
    u = H.Board10(fault, far_rule="skip", cells=[], env=told, frames=frames, **quirks)
    u.card[exp["pl_design"]["card_name"]] = pl
    rec = s1a_run.execute(u, exp, out, lambda con, cmd, path: con.load(cmd, path), known(name, pins) if kn is None else kn, len(pl), f"{zlib.crc32(pl) & 0xFFFFFFFF:08x}",
                          f"s56{abs(hash(name)) % 100000:05d}.bin", name)
    return rec, u, out


def good_run(name: str) -> Path:
    """A stored run of the pretend board that went through, made once and copied by whoever needs it."""
    def make():
        rec, _, out = run56(name)
        assert (rec["verdict"], rec["problems"]) == ("PASS", []), rec["problems"]
        return out
    return once(("stored", name), make)


STORED = ("s5_6a_17A6", "s5_6b_17A6")                     # where the board's runs of S5.6 are stored, by name


def tree_without_s5_6() -> Path:
    """A tree like this one in which no run of S5.6 is stored, made once. The programs are copied, since each finds the
    repository from where it lies; everything else is there by links, but the directories of S5.6's stored runs, which are
    left out. It is no git checkout. What part 2 says for want of part 1 is asked there, now that part 1 is stored here."""
    def make():
        tree = Path(scratch_dirs.mkdtemp(prefix="smtree56_"))
        shutil.copytree(ROOT / "host", tree / "host", ignore=shutil.ignore_patterns("__pycache__"))
        for q in sorted(ROOT.iterdir()):
            if q.name not in ("host", "evidence", ".git"):
                os.symlink(q, tree / q.name)
        (tree / "evidence").mkdir()
        for q in sorted((ROOT / "evidence").iterdir()):
            if q.name not in STORED:
                os.symlink(q, tree / "evidence" / q.name)
        return tree
    return once("tree without s5.6", make)
