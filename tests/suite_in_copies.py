#!/usr/bin/env python3
"""The whole suite in less time: its test files shared out over several copies of the tree.

    python3 -B tests/suite_in_copies.py              eight copies; exit 0 if every test file passed, 1 if not, 2 if it was not all run
    python3 -B tests/suite_in_copies.py --jobs 4     four copies
    python3 -B tests/suite_in_copies.py --help       says this and runs nothing

For the check after a change while the work goes on. **It does not take the place of the one run of the whole suite
(`python3 -B -m unittest discover -s tests`), which is still made before a push, before a board run of changed programs
and before a stage is closed.** The one run has all test files in one process, one after the other in one tree; here
each file has a process of its own and a copy as it was made. So a file that spoils the next one — it leaves a file
behind, changes a module, sets a variable — fails the one run and passes here (docs/s4_plan.md, section 21, has a
case of what one run left in a tree for the next).
The other way round, a file that passes only because of one before it fails here and passes there.

The tests share `build/` and so cannot run side by side in one tree; the copies are made as the mutant tool makes its
own (tests/mutants.py: `scratch`, `suite`), from the working tree as it stands, what is not committed included. Once
"copies made" is printed the working tree may be changed again. No suite here can open the board's console. It takes
as much of the machine as it has copies: not while a board is in use, and not beside a run of the mutant tool.

A run stopped by SIGTERM lets the files in work end (some take ten minutes), removes its copies and exits 2; Ctrl-C at
a terminal reaches those files too, and they are then said to have failed. Killed outright it leaves its copies: directories `selfmap_mutants_*` where temporary files go, about 1 GB each.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mutants  # noqa: E402

TIMES = Path("build") / "suite_in_copies.json"       # how long each file took the last time it passed here: only the order is taken from it
SPARE = 1 << 30                                      # bytes wanted free for each copy beyond its own size: what a file writes while it runs
SHOWN = 60                                           # lines shown of what a failing file printed


def size(tree: Path) -> int:
    """The bytes of a tree as the mutant tool copies it, near enough: without `.git`."""
    total = 0
    for d, dirs, files in os.walk(tree):
        dirs[:] = [n for n in dirs if n != ".git"]
        total += sum(os.lstat(os.path.join(d, n)).st_size for n in files)
    return total


def in_order(files: list[str], times: dict) -> list[str]:
    """The slowest first, so that no long file is begun when the rest is done; a file of no known time before them all."""
    return sorted(files, key=lambda f: (-times[f] if isinstance(times.get(f), (int, float)) else float("-inf"), f))


def known_times(path: Path) -> dict:
    """The times of the last run, or none: they decide the order and nothing else, so a file that cannot be read is no fault."""
    try:
        times = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return times if isinstance(times, dict) else {}


def how_many(tree: Path) -> int | None:
    """How many tests unittest finds in a tree when it looks for all of them, as the one run does; None if it does not say."""
    r = subprocess.run([sys.executable, "-B", "-c", "import unittest; print('found', unittest.defaultTestLoader.discover('tests').countTestCases())"],
                       cwd=tree, capture_output=True, text=True, env={**os.environ, **mutants.NO_BOARD, **mutants.COMPILER})
    found = re.findall(r"^found (\d+)$", r.stdout, re.M)
    return int(found[-1]) if r.returncode == 0 and found else None


def state_of(root: Path) -> str:
    """Which tree this is: its commit, and whether anything in it differs from that."""
    def git(*a: str) -> str | None:
        r = subprocess.run(["git", *a], cwd=root, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    head, changed = git("rev-parse", "--short", "HEAD"), git("status", "--porcelain")
    if head is None or changed is None:
        return "no git commit known"
    return f"{head}, " + (f"with {len(changed.splitlines())} path(s) changed or new" if changed else "nothing changed")


def shared_out(files: list[str], trees: list[Path], stopped: threading.Event, say) -> dict[str, tuple[str, float, str]]:
    """Every file run once, each copy taking the next file when it is done with one: {file: (summary, seconds, what it printed)}.
    After `stopped` no further file is begun; a file that was not run is not in what is returned."""
    left, done, lock = list(files), {}, threading.Lock()

    def work(tree: Path) -> None:
        while True:
            with lock:
                if stopped.is_set() or not left:
                    return
                file = left.pop(0)
            began, said = time.monotonic(), []
            _, summary = mutants.suite(tree, (file,), said)
            took = time.monotonic() - began
            with lock:
                done[file] = (summary, took, "".join(said))
                say(f"{'ok  ' if mutants.passed(summary) else 'FAIL'} {file:32s} {took:6.0f} s  {summary.split('; ')[0]}   [{len(done)}/{len(files)}]")
    with concurrent.futures.ThreadPoolExecutor(len(trees)) as pool:
        for f in [pool.submit(work, t) for t in trees]:
            f.result()
    return done


def verdict(files: list[str], done: dict, found: int | None) -> tuple[int, list[str]]:
    """What is said of a run, and its exit code. Passed is: every file was run, each ran tests and passed, and between
    them they ran as many tests as unittest finds when it looks for all — a file not asked for is not passed over."""
    ran = sum(mutants.count(s) for s, _, _ in done.values())
    failed = [f for f in files if f in done and not mutants.passed(done[f][0])]
    not_run = [f for f in files if f not in done]
    lines = [f"FAILED   {f}: {done[f][0]}" for f in failed]
    if not_run:
        lines.append(f"NOT RUN  {len(not_run)} of {len(files)} files: {', '.join(not_run)}")
    elif found is None:
        lines.append("NOT KNOWN how many tests there are: unittest could not look for all of them")
    elif ran != found:
        lines.append(f"COUNT    {ran} tests ran, and unittest finds {found}")
    skipped = sum(int(n) for s, _, _ in done.values() for n in re.findall(r"skipped=(\d+)", s))
    good = not lines and bool(files)
    lines.append(f"{'PASSED' if good else 'NOT PASSED'}: {ran} tests in {len(done)} of {len(files)} files, {skipped} skipped"
                 + (" — not the one run of the whole suite, which is still made before a push" if good else ""))
    return (0 if good else 2 if not_run or not files else 1 if failed or found is not None else 2), lines


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--jobs", type=int, default=8, help="how many copies, one test file at a time in each (default 8)")
    a = p.parse_args(argv)
    if a.jobs < 1:
        p.error("--jobs is to be 1 or more")
    root = mutants.ROOT

    def say(line: str) -> None:
        print(line, flush=True)
    files = sorted(f.name for f in (root / "tests").glob("test_*.py"))
    jobs = max(1, min(a.jobs, len(files)))
    wanted, free = jobs * (size(root) + SPARE), shutil.disk_usage(tempfile.gettempdir()).free
    if free < wanted:
        say(f"only {free >> 20} MB free in {tempfile.gettempdir()}; {wanted >> 20} MB wanted for {jobs} copies: nothing was run")
        return 2
    stopped = threading.Event()
    before = {s: signal.signal(s, lambda *_: stopped.set()) for s in (signal.SIGINT, signal.SIGTERM)}
    trees: list[Path] = []
    began = time.monotonic()
    try:
        say(f"the tree: {state_of(root)}; {len(files)} test files, {jobs} copies")
        for _ in range(jobs):
            if stopped.is_set():                    # a signal while the copies are made: no further copy, and no file is begun
                break
            trees.append(mutants.scratch())
            mutants.MADE[trees[-1]] = mutants.within(trees[-1])
        say(f"copies made in {time.monotonic() - began:.0f} s")
        found = how_many(trees[0]) if trees else None
        done = shared_out(in_order(files, known_times(root / TIMES)), trees, stopped, say) if trees else {}
    finally:
        for t in trees:
            mutants.MADE.pop(t, None)
            shutil.rmtree(t.parent, ignore_errors=True)
        for s, handler in before.items():
            signal.signal(s, handler)
    code, lines = verdict(files, done, found)
    for f in files:
        if f in done and not mutants.passed(done[f][0]):
            say(f"---- {f}: the end of what it printed")
            say("\n".join(done[f][2].splitlines()[-SHOWN:]))
    for line in lines:
        say(line)
    say(f"{time.monotonic() - began:.0f} s")
    if code == 0:
        (root / TIMES).parent.mkdir(exist_ok=True)
        (root / TIMES).write_text(json.dumps({f: round(t, 1) for f, (_, t, _) in sorted(done.items())}, indent=1) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
