#!/usr/bin/env python3
"""Run 1 of BRAM.13 (the clock of the memories stopped for each write), made alone — docs/bram_plan.md, sections 45, 46.

    run_alone.py        the checks before the run, and nothing else: no serial port is opened, nothing is written
    run_alone.py --go   the checks, a U-Boot `reset`, the run by host/s1a_run.py, and the stored run taken again

It stands in for the chain of BRAM.13, which is halted at its run00 and stays so. It decides nothing of its own:
every check and the judgement are calls of host/bramw_chain.py, host/s2_2_chain.py and host/s1a_run.py as they are.
Nothing is run again: a run directory that is there ends it."""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
os.environ["SELFMAP_CONSOLE_LOG"] = str(HERE / "resets_console.log")       # before the console is imported, as the chain's runner has it
sys.path.insert(0, str(ROOT / "host"))
import bramw_chain as ch  # noqa: E402
import bramw_states as st  # noqa: E402
import s1a_run  # noqa: E402
from s2_2_chain import KEPT_IMAGE, came_up_fresh, declared, ready  # noqa: E402

STEP, K = 13, st.STOPPED
OUT = HERE / f"run{K:02d}"


def before(base: dict) -> str:
    """Why the run is not made, or ""."""
    usb = subprocess.run(["lsusb"], capture_output=True, text=True).stdout
    kept = json.loads((ch.DIRS[STEP] / ch.kept_name(STEP, K)).read_text())
    return ("the run directory is there: nothing is run again" if OUT.exists() else ""
            ) or ("the tree is not clean" if subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout.strip() else ""
            ) or ("lsusb: a device of 0403: is attached, or no CH340" if "0403:" in usb or "1a86:7523" not in usb else ""
            ) or ("the set the build writes now is not the set kept beside the halted run" if kept != base else ""
            ) or ch.read_side_stands(STEP) or ch.prediction_stands() or ch.up_to(STEP, ch.DIRS) or ready(HERE, base) or ch.refusal(STEP, K, OUT)


def main() -> int:
    base, known = ch.built_sets(STEP)[K], s1a_run.known_for(st.set_name(STEP, 0))
    why = before(base)
    if why:
        print(f"HELD: nothing was sent: {why}"); return 1
    if sys.argv[1:] != ["--go"]:
        print(f"the checks before the run hold; the set is {st.set_name(STEP, K)}; nothing was sent"); return 0
    (HERE / KEPT_IMAGE).write_bytes(s1a_run.IMAGE.read_bytes())
    (HERE / ch.kept_name(STEP, K)).write_text(json.dumps(base, indent=1) + "\n")
    from uboot_console import UB
    try:
        came_up_fresh(UB, OUT.name)
    except RuntimeError as e:
        print(f"HELD: {e}"); return 1
    r = subprocess.run([sys.executable, "-B", str(ROOT / "host" / "s1a_run.py"), *ch.arguments(STEP, K, OUT), "--go"], capture_output=True, text=True)
    (HERE / f"{OUT.name}.out").write_text(r.stdout + r.stderr)
    OUT.mkdir(exist_ok=True)
    again = ch.read_run(OUT, STEP, K, s1a_run.with_cor1(st.set_name(STEP, K), base, known), known, declared(HERE, base))
    (HERE / "taken_again.json").write_text(json.dumps({k: v for k, v in again.items() if k != "_table"}, indent=1) + "\n")
    print(f"{OUT.name}: {again.get('writes', '?')} write(s), {again.get('lines_that_hold', '?')} of {again.get('lines', '?')} lines hold, the judge: {again.get('judge')}")
    for p in again["problems"]:
        print(f"  {p}")
    if again["problems"]:
        print(f"NOT A PASSING RUN — {ch.AFTER_A_HALT}")
    return 1 if again["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
