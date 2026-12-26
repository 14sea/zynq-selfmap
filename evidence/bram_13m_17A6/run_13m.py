#!/usr/bin/env python3
"""The one run of the experiment of 2026-12-26 — README.md here.

    run_13m.py        the checks before the run, and the run script's own dry run: no serial port is opened, nothing is sent
    run_13m.py --go   the checks, a U-Boot `reset`, the run by host/s1a_run.py, and what the stored result says (look.py)

One run and no other: a run directory that is there ends it, and nothing is run again whatever the run said.

The run is made by host/s1a_run.py as every run is, as the set bram_13_0 (its layout, its judge), with three things
given it otherwise, in a process of its own (`--child`): the set is the experiment's (expected_bram_13m.json), the
image is the experiment's (build/prober_x/prober.bin), and the judge is told of the experiment ("x_mask"). The image
the project's runs are made with is not touched and is held, before anything is sent, to be the one it was."""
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
STAGE = "bram_13_0"
SET = HERE / "expected_bram_13m.json"
IMAGE_X = ROOT / "build" / "prober_x" / "prober.bin"
OUT = HERE / "run00"
KEPT_IMAGE = HERE / "prober.bin"                         # the image the run was made with, kept beside it: the experiment's


def child(argv: list[str]) -> int:
    """host/s1a_run.py itself, given the experiment's set, image and word to the judge."""
    sys.path.insert(0, str(ROOT / "host"))
    import s1a_run
    s1a_run.STAGES[STAGE] = dict(s1a_run.STAGES[STAGE], expected=SET)
    s1a_run.IMAGE = IMAGE_X
    known_for = s1a_run.known_for
    s1a_run.known_for = lambda stage: dict(known_for(stage), x_mask=True)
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
        return "the experiment's set is not written (make_set.py --write)", ""
    exp = json.loads(SET.read_text())
    # the two images, built again from the source as it stands: the experiment's is the set's, the other is the one it was
    for build, flags in (("prober", []), ("prober_x", ["X=-DSM_X_MASK"])):
        r = subprocess.run(["make", "-s", "-B", "-C", str(ROOT / "prober"), "image", "twin", f"BUILD={ROOT / 'build' / build}", *flags], capture_output=True, text=True)   # -B: built whatever is there
        if r.returncode:
            return f"the image of build/{build} could not be built: {(r.stdout + r.stderr).strip()[-300:]}", ""
    image = IMAGE_X.read_bytes()
    if (sha(image), len(image), f"{zlib.crc32(image) & 0xFFFFFFFF:08x}") != (exp["image_sha256"], exp["image_bytes"], exp["image_crc32"]):
        return "the experiment's image as built now is not the image the set declares", ""
    if KEPT_IMAGE.is_file() and KEPT_IMAGE.read_bytes() != image:
        return "the experiment's image as built now is not the image kept beside the run", ""
    r = subprocess.run([sys.executable, "-B", str(HERE / "make_set.py")], capture_output=True, text=True)      # the set made again, and all it holds
    if r.returncode or "the set beside this file is the one made now" not in r.stdout:
        return f"the set beside this file is not the one made now, or what it is made from does not hold: {(r.stdout + r.stderr).strip()[-300:]}", ""
    t = ROOT / "build" / "x_place_test"
    r = subprocess.run(["cc", "-std=c99", "-O1", "-Wall", "-Wextra", "-Werror", "-DSM_X_MASK", "-I", str(ROOT / "prober"), "-o", str(t), str(HERE / "x_place_test.c")],
                       capture_output=True, text=True)
    r = subprocess.run([str(t)], capture_output=True, text=True) if r.returncode == 0 else r
    if r.returncode or ", 0 wrong" not in r.stdout:
        return f"the bound of what the experiment's image may send as zero does not hold on the host: {(r.stdout + r.stderr).strip()[-300:]}", ""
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
    KEPT_IMAGE.write_bytes(IMAGE_X.read_bytes())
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
    look = subprocess.run([sys.executable, "-B", str(HERE / "look.py"), str(OUT)], capture_output=True, text=True)
    (HERE / "look.out").write_text(look.stdout + look.stderr)
    print(look.stdout.rstrip()[-6000:])
    if look.returncode:
        print(f"look.py ended with code {look.returncode}: {look.stderr.strip()[-600:]}")
    return 0 if r.returncode == 0 and look.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
