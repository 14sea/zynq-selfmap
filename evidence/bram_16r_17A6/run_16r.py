#!/usr/bin/env python3
"""A run of the search made again — README.md here. One run for a side.

    run_16r.py low|high        the checks before the run, and the run script's own dry run: no serial port is opened, nothing is sent
    run_16r.py low|high --go   the checks, a U-Boot `reset`, the run by host/s1a_run.py, and what the stored result says (look_16r.py)

One run for a side and no other: a run directory that is there ends it, and nothing is run again whatever the run
said. **Each run is made on the owner's word for that run, and whatever it said the board is switched off and on by
the owner before anything else is run on it:** a run sends bits of the gap other than they read, and what that leaves
in the device is what the run asks. The run of the high side is made only after the run of the low side is stored,
committed as it came, and read.

A run is made by host/s1a_run.py as every run is, in the place of the search's set for its side (bram_16_0, bram_16_1),
with two things given it otherwise, in a process of its own (`--child`): the set is the experiment's
(expected_bram_16r_low.json, _high), and the judge is the stage's with the experiment's part (x16r.py). The image is
the project's as BRAM.15 built it, held before anything is sent to be the one kept beside the search's run. No program
under host/ or prober/ is changed."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SIDES = ("low", "high")
STAGES = ("bram_16_0", "bram_16_1")                      # the search's set of each side, in whose place the experiment's is run
IMAGE = ROOT / "build" / "prober" / "prober.bin"
KEPT_IMAGE = HERE / "prober.bin"                         # the image the runs were made with, kept beside them
SEARCH_S_IMAGE = ROOT / "evidence" / "bram_16_17A6" / "prober.bin"
REC, FIXED = 480, 64 + 16                                # a record's words; the header's words without the log of accesses


def set_of(side: int) -> Path:
    return HERE / f"expected_bram_16r_{SIDES[side]}.json"


def out_of(side: int) -> Path:
    return HERE / f"run_{SIDES[side]}"


def log_accesses(exp: dict) -> int:
    """How many accesses the run's log has, from the set's own count of words: the header is 64 + 16 + two words an access."""
    n, over = divmod(exp["result_words"] - exp["records"] * REC - FIXED, 2)
    if over or n <= 0:
        raise ValueError("the set's count of words is not a header and a whole number of records")
    return n


def child(side: int, argv: list[str]) -> int:
    """host/s1a_run.py itself, given the experiment's set and judge."""
    sys.path.insert(0, str(ROOT / "host"))
    sys.path.insert(0, str(HERE))
    import s1a_run
    import x16r
    stage = STAGES[side]
    if x16r.stage_of(side) != stage:
        print("REFUSED: the experiment's judge is of another set"); return 2
    s1a_run.STAGES[stage] = dict(s1a_run.STAGES[stage], expected=set_of(side), judge=x16r.Layout(side, log_accesses(json.loads(set_of(side).read_text()))))
    sys.argv = ["s1a_run.py", "--stage", stage, *argv]
    return s1a_run.main()


def run_child(side: int, *argv: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--child", SIDES[side], *argv], capture_output=True, text=True)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def before(side: int, go: bool) -> tuple[str, str]:
    """Why the run is not made, or "" — and the run script's dry run."""
    out, the_set = out_of(side), set_of(side)
    if out.exists() or out.is_symlink():
        return f"the run directory of the {SIDES[side]} side is there: nothing is run again", ""
    if not the_set.is_file():
        return "the experiment's set is not written (set_16r.py --write)", ""
    if go and side == 1 and not (out_of(0) / "result.bin").is_file():
        return "the run of the low side is not stored: the run of the high side is made after it", ""
    exp = json.loads(the_set.read_text())
    if exp.get("experiment", {}).get("side") != SIDES[side]:
        return "the set is not of this side", ""
    r = subprocess.run(["make", "-s", "-B", "-C", str(ROOT / "prober"), "image", "twin"], capture_output=True, text=True)   # -B: built again from the source as it stands
    if r.returncode:
        return f"the image could not be built: {(r.stdout + r.stderr).strip()[-300:]}", ""
    image = IMAGE.read_bytes()
    if (sha(image), len(image), f"{zlib.crc32(image) & 0xFFFFFFFF:08x}") != (exp["image_sha256"], exp["image_bytes"], exp["image_crc32"]):
        return "the image as built now is not the image the set declares", ""
    if image != SEARCH_S_IMAGE.read_bytes() or (KEPT_IMAGE.is_file() and KEPT_IMAGE.read_bytes() != image):
        return "the image as built now is not the image kept beside the search's run, or beside these runs", ""
    env = dict(os.environ, SELFMAP_NO_BOARD="1")
    r = subprocess.run([sys.executable, "-B", str(HERE / "set_16r.py")], capture_output=True, text=True, env=env)      # the sets made again, and all they hold
    if r.returncode or f"the set of the {SIDES[side]} side beside this file is the one made now" not in r.stdout:
        return f"the set beside this file is not the one made now, or what it is made from does not hold: {(r.stdout + r.stderr).strip()[-300:]}", ""
    r = subprocess.run([sys.executable, "-B", str(HERE / "rehearse_16r.py")], capture_output=True, text=True, env=env)      # the rehearsal on the twin, with the image's source as it stands
    if r.returncode or r.stdout.strip().splitlines()[-1:] != ["ALL AS WRITTEN"]:
        return f"the rehearsal on the twin is not as written: {(r.stdout + r.stderr).strip()[-300:]}", ""
    dry = run_child(side, "--out", str(out), "--dry-run")
    if dry.returncode:
        return ((dry.stdout + dry.stderr).strip().splitlines() or ["the run script's dry run ended with a code and said nothing"])[-1], ""
    if go:
        if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip():
            return "the tree is not clean", dry.stdout
        usb = subprocess.run(["lsusb"], capture_output=True, text=True).stdout
        if "0403:" in usb or "1a86:7523" not in usb:
            return "lsusb: a device of 0403: is attached, or no CH340", dry.stdout
    return "", dry.stdout


def main(argv: list[str]) -> int:
    if argv[1:2] == ["--child"] and argv[2:3] and argv[2] in SIDES:
        return child(SIDES.index(argv[2]), argv[3:])
    if not argv[1:2] or argv[1] not in SIDES or argv[2:] not in ([], ["--go"]):
        print(__doc__); return 2
    side, go = SIDES.index(argv[1]), argv[2:] == ["--go"]
    out = out_of(side)
    why, dry = before(side, go)
    if why:
        print(f"HELD: nothing was sent: {why}"); return 1
    if not go:
        print(dry.rstrip())
        print(f"\nthe {SIDES[side]} side: the checks before the run hold (the tree, lsusb and — for the high side — the stored run of the low side are asked only with --go); nothing was sent")
        return 0
    KEPT_IMAGE.write_bytes(IMAGE.read_bytes())
    os.environ["SELFMAP_CONSOLE_LOG"] = str(HERE / f"resets_console_{SIDES[side]}.log")       # before the console is imported, as the chains' runner has it
    sys.path.insert(0, str(ROOT / "host"))
    from s2_2_chain import came_up_fresh
    from uboot_console import UB
    try:
        came_up_fresh(UB, out.name)
    except RuntimeError as e:
        print(f"HELD: {e}"); return 1
    r = run_child(side, "--out", str(out), "--go")
    (HERE / f"{out.name}.out").write_text(r.stdout + r.stderr)
    print(f"the run script ended with code {r.returncode}; its last lines:")
    for line in (r.stdout + r.stderr).strip().splitlines()[-3:]:
        print(f"  {line[:600]}")
    if not (out / "result.bin").is_file():
        print("NO RESULT IS STORED: nothing more is sent; the board is switched off and on by hand before anything else"); return 1
    look = subprocess.run([sys.executable, "-B", str(HERE / "look_16r.py"), SIDES[side], str(out)], capture_output=True, text=True, env=dict(os.environ, SELFMAP_NO_BOARD="1"))
    (HERE / f"look_{SIDES[side]}.out").write_text(look.stdout + look.stderr)
    shown = look.stdout[look.stdout.find("IN SHORT"):] if "IN SHORT" in look.stdout else look.stdout
    print(shown.rstrip()[-9000:])
    if look.returncode:
        print(f"look_16r.py ended with code {look.returncode}: {look.stderr.strip()[-600:]}")
    if r.returncode:
        print("THE RUN DID NOT END AS A WHOLE RUN ENDS: nothing more is sent, nothing is written back")
    print("WHATEVER THE RUN SAID: the board is switched off and on by the owner before anything else is run on it")
    return 0 if r.returncode == 0 and look.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
