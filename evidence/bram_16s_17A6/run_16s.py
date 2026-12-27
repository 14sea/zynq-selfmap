#!/usr/bin/env python3
"""The one run of the second experiment of 2026-12-27 — README.md here.

    run_16s.py        the checks before the run, and the run script's own dry run: no serial port is opened, nothing is sent
    run_16s.py --go   the checks, a U-Boot `reset`, the run by host/s1a_run.py, and what the stored result says (look_16s.py)

One run and no other: a run directory that is there ends it, and nothing is run again whatever the run said. **Whatever
it said, the board is switched off and on by the owner before anything else is run on it:** the run sends a bit of the
gap other than it reads, and what that leaves in the device is what the run asks.

The run is made by host/s1a_run.py as every run is, in the place of the set bram_16_0 (the search's run of the low
side, whose first write halted it), with two things given it otherwise, in a process of its own (`--child`): the set
is the experiment's (expected_bram_16s.json), and the judge is the stage's with the experiment's part (x16s.py). The image is the
project's as BRAM.15 built it, held before anything is sent to be the one kept beside the search's run. No program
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
STAGE = "bram_16_0"
SET = HERE / "expected_bram_16s.json"
IMAGE = ROOT / "build" / "prober" / "prober.bin"
OUT = HERE / "run00"
KEPT_IMAGE = HERE / "prober.bin"                         # the image the run was made with, kept beside it
SEARCH_S_IMAGE = ROOT / "evidence" / "bram_16_17A6" / "prober.bin"
REC, FIXED = 480, 64 + 16                                # a record's words; the header's words without the log of accesses


def log_accesses(exp: dict) -> int:
    """How many accesses the run's log has, from the set's own count of words: the header is 64 + 16 + two words an access."""
    n, over = divmod(exp["result_words"] - exp["records"] * REC - FIXED, 2)
    if over or n <= 0:
        raise ValueError("the set's count of words is not a header and a whole number of records")
    return n


def child(argv: list[str]) -> int:
    """host/s1a_run.py itself, given the experiment's set and judge."""
    sys.path.insert(0, str(ROOT / "host"))
    sys.path.insert(0, str(HERE))
    import s1a_run
    import x16s
    if x16s.STAGE != STAGE:
        print("REFUSED: the experiment's judge is of another set"); return 2
    s1a_run.STAGES[STAGE] = dict(s1a_run.STAGES[STAGE], expected=SET, judge=x16s.Layout(log_accesses(json.loads(SET.read_text()))))
    sys.argv = ["s1a_run.py", "--stage", STAGE, *argv]
    return s1a_run.main()


def run_child(*argv: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--child", *argv], capture_output=True, text=True)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def before(go: bool) -> tuple[str, str]:
    """Why the run is not made, or "" — and the run script's dry run."""
    if OUT.exists() or OUT.is_symlink():
        return "the run directory is there: nothing is run again", ""
    if not SET.is_file():
        return "the experiment's set is not written (set_16s.py --write)", ""
    exp = json.loads(SET.read_text())
    r = subprocess.run(["make", "-s", "-B", "-C", str(ROOT / "prober"), "image", "twin"], capture_output=True, text=True)   # -B: built again from the source as it stands
    if r.returncode:
        return f"the image could not be built: {(r.stdout + r.stderr).strip()[-300:]}", ""
    image = IMAGE.read_bytes()
    if (sha(image), len(image), f"{zlib.crc32(image) & 0xFFFFFFFF:08x}") != (exp["image_sha256"], exp["image_bytes"], exp["image_crc32"]):
        return "the image as built now is not the image the set declares", ""
    if image != SEARCH_S_IMAGE.read_bytes() or (KEPT_IMAGE.is_file() and KEPT_IMAGE.read_bytes() != image):
        return "the image as built now is not the image kept beside the search's run, or beside this one", ""
    env = dict(os.environ, SELFMAP_NO_BOARD="1")
    r = subprocess.run([sys.executable, "-B", str(HERE / "set_16s.py")], capture_output=True, text=True, env=env)      # the set made again, and all it holds
    if r.returncode or "the set beside this file is the one made now" not in r.stdout:
        return f"the set beside this file is not the one made now, or what it is made from does not hold: {(r.stdout + r.stderr).strip()[-300:]}", ""
    r = subprocess.run([sys.executable, "-B", str(HERE / "rehearse_16s.py")], capture_output=True, text=True, env=env)      # the rehearsal on the twin, with the image's source as it stands
    if r.returncode or r.stdout.strip().splitlines()[-1:] != ["ALL AS WRITTEN"]:
        return f"the rehearsal on the twin is not as written: {(r.stdout + r.stderr).strip()[-300:]}", ""
    dry = run_child("--out", str(OUT), "--dry-run")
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
    if argv[1:2] == ["--child"]:
        return child(argv[2:])
    go = argv[1:] == ["--go"]
    if argv[1:] and not go:
        print(__doc__); return 2
    why, dry = before(go)
    if why:
        print(f"HELD: nothing was sent: {why}"); return 1
    if not go:
        print(dry.rstrip())
        print("\nthe checks before the run hold (the tree and lsusb are asked only with --go); nothing was sent"); return 0
    KEPT_IMAGE.write_bytes(IMAGE.read_bytes())
    os.environ["SELFMAP_CONSOLE_LOG"] = str(HERE / "resets_console.log")       # before the console is imported, as the chains' runner has it
    sys.path.insert(0, str(ROOT / "host"))
    from s2_2_chain import came_up_fresh
    from uboot_console import UB
    try:
        came_up_fresh(UB, OUT.name)
    except RuntimeError as e:
        print(f"HELD: {e}"); return 1
    r = run_child("--out", str(OUT), "--go")
    (HERE / f"{OUT.name}.out").write_text(r.stdout + r.stderr)
    print(f"the run script ended with code {r.returncode}; its last lines:")
    for line in (r.stdout + r.stderr).strip().splitlines()[-3:]:
        print(f"  {line[:600]}")
    if not (OUT / "result.bin").is_file():
        print("NO RESULT IS STORED: nothing more is sent; the board is switched off and on by hand before anything else"); return 1
    look = subprocess.run([sys.executable, "-B", str(HERE / "look_16s.py"), str(OUT)], capture_output=True, text=True, env=dict(os.environ, SELFMAP_NO_BOARD="1"))
    (HERE / "look.out").write_text(look.stdout + look.stderr)
    print(look.stdout.rstrip()[-7000:])
    if look.returncode:
        print(f"look_16s.py ended with code {look.returncode}: {look.stderr.strip()[-600:]}")
    if r.returncode:
        print("THE RUN DID NOT END AS A WHOLE RUN ENDS: nothing more is sent, nothing is written back")
    print("WHATEVER THE RUN SAID: the board is switched off and on by the owner before anything else is run on it")
    return 0 if r.returncode == 0 and look.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
