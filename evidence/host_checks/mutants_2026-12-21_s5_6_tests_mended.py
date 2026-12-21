#!/usr/bin/env python3
"""Thirty mutants of S5.6 judged again by their nearest tests alone, after four tests were written anew (2026-12-21).

Not a run of tests/mutants.py: that tool runs the whole suite in a copy before it begins and in every copy after it
ends, and the owner said the whole suite is not to be run for this (no program has changed since it last passed).
This takes the tool's own functions — its scratch copies, its way of running test files in them, its reading of what
unittest said — and does only what the tool does for a mutant first: the nearest test files, unmutated for their count
and then with the mutant in. KILLED is the tool's: the files ran as many tests as without the mutant, and failed.
A mutant its nearest tests let live is said to have LIVED; the whole suite is not asked, so nothing is called SURVIVED.
"""
import concurrent.futures, importlib.util, queue, shutil, subprocess, sys
from pathlib import Path

ROOT = Path("/home/test/zynq_selfmap")
sys.path.insert(0, str(ROOT / "tests"))
spec = importlib.util.spec_from_file_location("mutants", ROOT / "tests" / "mutants.py")
m = importlib.util.module_from_spec(spec); sys.modules["mutants"] = m; spec.loader.exec_module(m)

TAKEN = list(range(4980, 4987)) + list(range(5090, 5094)) + [5131, 5132, 5145, 5146, 5153, 5154, 5158, 5159, 5160, 5161, 5162, 5167, 5170] + list(range(5195, 5201))
JOBS = 8


def main() -> int:
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    print(f"tree: {head}, {'nothing changed' if not dirty else 'CHANGED: ' + dirty[:200]}; the list has {len(m.MUTANTS)} mutants; {len(TAKEN)} taken, by their numbers in it", flush=True)
    chosen = [m.MUTANTS[i] for i in TAKEN]
    all_trees = [m.scratch() for _ in range(JOBS)]
    trees: queue.Queue = queue.Queue()
    for t in all_trees:
        m.MADE[t] = m.within(t); trees.put(t)
    try:
        n_near = {}
        for files in sorted({m.nearest(x) for x in chosen}):
            assert files, "a mutant taken has no nearest tests"
            killed, summary = m.suite(all_trees[0], files)
            print(f"unmutated, {' '.join(files)}: {summary}", flush=True)
            if killed or not m.passed(summary):
                print("the nearest tests do not pass without a mutant; nothing below would mean anything"); return 2
            n_near[files] = m.count(summary)

        def one(i: int):
            path, name, old, new, *which = m.MUTANTS[i]
            tree = trees.get()
            try:
                f = tree / path; original = f.read_text()
                want = which[0] + 1 if which else 1
                if original.count(old) < want or (not which and original.count(old) != 1):
                    return False, f"STALE    {i} {name}: its anchor occurs {original.count(old)} times in {path}"
                at = -1
                for _ in range(want):
                    at = original.index(old, at + 1)
                f.write_text(original[:at] + new + original[at + len(old):])
                try:
                    files = m.nearest(m.MUTANTS[i])
                    killed, summary = m.suite(tree, files)
                finally:
                    f.write_text(original)
                if killed and m.count(summary) == n_near[files]:
                    return True, f"KILLED   {i} {name:62s} {summary} [{' '.join(files)}]"
                if killed or not m.passed(summary) or m.count(summary) != n_near[files]:
                    return False, f"BROKEN   {i} {name:62s} {summary} [{' '.join(files)}: {n_near[files]} without it]"
                return False, f"LIVED    {i} {name:62s} {summary} [{' '.join(files)}] — the whole suite was not asked"
            finally:
                trees.put(tree)
        not_killed = 0
        with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
            for ok, line in pool.map(one, TAKEN):
                not_killed += not ok
                print(line, flush=True)
        print(f"{len(TAKEN)} mutants, {len(TAKEN) - not_killed} killed by their nearest tests, {not_killed} not")
        return 1 if not_killed else 0
    finally:
        for t in all_trees:
            shutil.rmtree(t.parent, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
