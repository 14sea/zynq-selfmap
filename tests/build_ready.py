"""build/ made ready for a test: the image built, the designs staged and the set of every stage written. That is what
the image's own tests do, and they are run for it as a command that must succeed (tests/test_prober_image.py).

A test that reads a set or the image asks for this itself, never once for its class or its file (docs/s2_plan.md,
section 25; docs/s4_plan.md, section 21; tests/test_stage_designs.py holds every test file to it): where a test of
the image fails, each test that asked is a test that ran and failed.

Until 2026-12-26 each of them ran the command anew. It takes a quarter of a minute, and one run of the suite made it
more than a thousand times: three quarters of the suite's time (docs/bram_plan.md, section 50). Here it is run once
for a state of the tree and of the environment, and again as soon as that state is another: a byte of a source, of
a program of the host, of a test file or of any other file of the tree; a file under build/ or among what is stored
that is changed, added or taken away; a word of the environment — by a test, by the mutant tool, by hand. A run that
failed is not kept: it is made again for every test that asks, and fails each.

What is kept is kept in the process and nowhere else. A new process knows nothing of the one before it, so what one
run of tests left in a tree is never taken for ready by the next (docs/s4_plan.md, section 21)."""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMAND = [sys.executable, "-B", "-m", "unittest", "tests.test_prober_image"]
BY_NAME_AND_TIME = ("build", "evidence", "imported", "local")   # at the top of the tree: too much to read at every look
PASSED_BY = (".git",)                                         # at the top of the tree: the repository, which no program of the step reads
SETTLE = 0.05                                                 # seconds between the end of the step and the look at what it left (see `ready`)
_ready_for: str | None = None                                 # the state the step last succeeded for, in this process


def files() -> list[tuple[str, os.DirEntry]]:
    """Every file of the tree, named from its root, in one order. A link is a file here and is not followed. Passed
    by are the repository (git writes its own files anew when it is only asked a question, as some tests ask it) and
    what Python keeps of a program it has read: that is made from a source that is counted, and no test writes one
    (every command here has -B)."""
    out: list[tuple[str, os.DirEntry]] = []
    stack = [""]
    while stack:
        d = stack.pop()
        for e in os.scandir(ROOT / d):
            name = d + e.name
            if not e.is_dir(follow_symlinks=False):
                out.append((name, e))
            elif e.name != "__pycache__" and name not in PASSED_BY:
                stack.append(name + "/")
    return sorted(out, key=lambda x: x[0])


def state() -> str:
    """One word for the tree and the environment as they are now. Of a file every byte: the sources, the programs,
    the tests, and whatever else the tree holds or comes to hold. Of the directories that are too much to read — what
    the step makes and what is stored — each file's name and the time of its last change: the time the system keeps
    and no program can set. A write, a rename, a change of the times that can be set: each moves it."""
    h = hashlib.sha256()
    for name, e in files():
        if name.split("/")[0] in BY_NAME_AND_TIME:
            h.update(f"changed\0{name}\0{e.stat(follow_symlinks=False).st_ctime_ns}\0".encode())
        else:
            raw = os.readlink(e.path).encode() if e.is_symlink() else Path(e.path).read_bytes()
            h.update(f"holds\0{name}\0{len(raw)}\0".encode() + raw)
    for k in sorted(os.environ):
        h.update(f"environment\0{k}\0{os.environ[k]}\0".encode())
    return h.hexdigest()


def ready() -> None:
    """build/ is ready when this returns; where the image's tests fail it raises, as the command did."""
    global _ready_for
    now = state()
    if now == _ready_for:
        return
    _ready_for = None                                         # whatever comes of this run, the state before it is ready no longer
    subprocess.run(COMMAND, cwd=ROOT, check=True, capture_output=True)
    # The time of a file's last change is kept no finer than the system's clock ticks (some milliseconds). A change
    # made right after the step, in the tick of the step's own last write, would leave that time as it is. So the
    # look at what the step left is taken when that tick is over: any change after it has a later time.
    time.sleep(SETTLE)
    _ready_for = state()
