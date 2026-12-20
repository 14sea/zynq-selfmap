#!/usr/bin/env python3
"""S5.6, part 3: the graph the device gave, held to the nets the design has — docs/s5_plan.md, sections 21 and 22.

    s5_6_compare.py [--dir DIR] [--write]     print the comparison as JSON; with --write also DIR/comparison.json

This is the one program of S5.6 that reads what hangs on what in the design (pl/s5b/nets.json, written by the
generator and committed with the build). **It runs only where the graph is in git**: DIR/graph.json as it stands is
the file the last commit has, and the nets are too. So the graph was set down before it was opened against the nets,
and the commits say in which order. It reads no result and judges no run: the graph is what the chain wrote.

What it gives:

  * **missed** — an input the design has on a LUT, and the graph has it on something else or does not have it;
  * **not there** — an input the graph has on a LUT, and the design has it on something else;
  * the inputs on a bit of the register, the same way;
  * **the controls** — every asking of the device, a source turned and a LUT watched in a member, set against what the
    nets say of it: those in which the nets have no way from the source to the LUT must have read nothing;
  * each difference with the row of sources through which the device was read there.

Nothing is changed to make the two agree, and no run is made again for it."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "host"))
import s5_6_find  # noqa: E402
import s5_6_states as st  # noqa: E402

DIR = ROOT / "evidence" / "s5_6b_17A6"
GRAPH, COMPARISON = "graph.json", "comparison.json"
NETS = ROOT / "pl" / "s5b" / "nets.json"


def in_git(path: Path) -> str:
    """Why `path` is not in git as it stands: "" if the last commit has this file with these bytes."""
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(path.parent), *args], capture_output=True, text=True)
    try:
        if path.is_symlink() or not path.is_file():
            return f"{path.name} is not there as a file"
        tree = git("ls-tree", "HEAD", "--", path.name)
        if tree.returncode or not tree.stdout.strip():
            return f"{path.name} is not in the last commit"
        meta = tree.stdout.split("\t")[0].split()
        mine = git("hash-object", "--no-filters", "--", path.name)
        if mine.returncode or meta[0] not in ("100644", "100755") or meta[2] != mine.stdout.strip():
            return f"{path.name} is not in the last commit as it stands"
        return ""
    except OSError as e:
        return f"git could not be asked about {path.name}: {e}"


def last_commit(path: Path) -> str | None:
    """The commit that last changed a file."""
    r = subprocess.run(["git", "-C", str(path.parent), "log", "-1", "--format=%H", "--", path.name], capture_output=True, text=True)
    return r.stdout.strip() or None if not r.returncode else None


def before(first: str | None, second: str | None, where: Path) -> bool | None:
    """Whether one commit is the other or lies before it in its history; None where git does not say."""
    if not first or not second:
        return None
    r = subprocess.run(["git", "-C", str(where), "merge-base", "--is-ancestor", first, second], capture_output=True, text=True)
    return True if r.returncode == 0 else False if r.returncode == 1 else None


def same(a: dict | None, b: dict | None) -> bool:
    return a is not None and b is not None and dict(a) == dict(b)


def compare(found: dict, nets: dict) -> dict:
    """The graph held to the nets: `found` as the chain wrote it, `nets` as the generator did."""
    if found.get("schema") != s5_6_find.SCHEMA or nets.get("schema") != "probe_design_nets":
        raise ValueError("not a graph of S5.6 and the nets of a probe design")
    mine, theirs, rows = found["pins"], nets["pins"], found["seen_through"]
    if [len(six) for six in mine] != [st.INPUTS] * st.LUTS or [len(six) for six in theirs] != [st.INPUTS] * st.LUTS:
        raise ValueError(f"not {st.LUTS} LUTs of {st.INPUTS} inputs on both sides")
    out: dict = {"missed": [], "not_there": [], "register_inputs_other": [], "listed": len(found.get("listed", []))}
    for y in range(st.LUTS):
        for j in range(st.INPUTS):
            a, b = mine[y][j], theirs[y][j]
            if same(a, b):
                continue
            line = {"lut": y, "input": j, "the_design_has": b, "the_graph_has": a, "seen_through": rows[y][j]}
            if "lut" in b:
                out["missed"].append(line)
            if a is not None and "lut" in a:
                out["not_there"].append(line)
            if "register" in b and not (a is not None and "lut" in a):
                out["register_inputs_other"].append(line)
    design = [p for six in theirs for p in six]
    graph = [p for six in mine for p in six]
    controls = {"askings": 0, "the_nets_say_nothing": 0, "of_those_read_something": [], "the_nets_say_a_turn": 0, "of_those_read_nothing": []}
    for j, member in enumerate(st.MEMBERS):
        said = s5_6_find.reaches(theirs, j)
        read: dict[tuple, set] = {s: set() for s in said}
        for y in range(st.LUTS):
            for source in rows[y][j]:
                read[next(iter(source.items()))].add(y)
        for source in sorted(said):
            for y in range(st.LUTS):
                if source == ("lut", y):
                    continue
                controls["askings"] += 1
                turns, did = y in said[source], y in read[source]
                controls["the_nets_say_a_turn" if turns else "the_nets_say_nothing"] += 1
                if turns != did:
                    controls["of_those_read_nothing" if turns else "of_those_read_something"].append({"member": member, "source": s5_6_find.name_of(source), "lut": y})
    out.update(counts={"inputs": st.LUTS * st.INPUTS,
                       "on_a_lut_in_the_design": sum(1 for p in design if "lut" in p), "on_a_lut_in_the_graph": sum(1 for p in graph if p is not None and "lut" in p),
                       "on_the_register_in_the_design": sum(1 for p in design if "register" in p),
                       "on_the_register_in_the_graph": sum(1 for p in graph if p is not None and "register" in p),
                       "alike": sum(1 for a, b in zip(graph, design) if same(a, b)),
                       "missed": len(out["missed"]), "not_there": len(out["not_there"]), "register_inputs_other": len(out["register_inputs_other"])},
               controls=controls)
    out["the_graph_is_the_design_s"] = out["counts"]["alike"] == st.LUTS * st.INPUTS and not controls["of_those_read_something"] and not controls["of_those_read_nothing"]
    return out


def named(path: Path, root: Path) -> str:
    return str(path.relative_to(root) if path.is_relative_to(root) else path)


def main(argv: list[str] | None = None, nets: Path = NETS, root: Path = ROOT) -> int:
    """`nets` and `root`: the design's nets and the repository they and the graph are in — the repository's own, but
    where a test has made up both."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=DIR)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    for path in (a.dir / GRAPH, nets):
        why = in_git(path)
        if why:
            print(f"REFUSED: the graph is held to the nets only where both are in git as they stand: {why}"); return 2
    try:
        result = compare(json.loads((a.dir / GRAPH).read_text()), json.loads(nets.read_text()))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"REFUSED: {type(e).__name__}: {e}"); return 2
    nets_at, graph_at = last_commit(nets), last_commit(a.dir / GRAPH)
    result = {"schema": "s5_6_comparison", "schema_version": 1, "graph": {"file": named(a.dir / GRAPH, root), "last_changed_in": graph_at},
              "nets": {"file": named(nets, root), "last_changed_in": nets_at, "in_git_before_the_graph": bool(before(nets_at, graph_at, root)) and nets_at != graph_at}, **result}
    text = json.dumps(result, indent=1) + "\n"
    if a.write:
        (a.dir / COMPARISON).write_text(text)
    print(text, end="")
    return 0 if result["the_graph_is_the_design_s"] else 1


if __name__ == "__main__":
    sys.exit(main())
