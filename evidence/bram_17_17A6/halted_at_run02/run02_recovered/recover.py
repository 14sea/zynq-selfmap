#!/usr/bin/env python3
"""The result of run 2 of BRAM.17 as it halted (2026-12-28), read back from the card — docs/bram_plan.md, section 70.

The prober ended whole, and the run script saved its result to the card (sb3232da.bin) and held the card's copy to the
board's crc32 of the result (c4221b73). Then the console lost characters, and one piece of the result could not be
pulled whole in five attempts (the record of that run: run.json of run02, beside this directory). The chain halted.
The owner, 2026-12-28: read the result back from the card, the board switched off and on first; then make the run again.

    recover.py            what would be sent; nothing is
    recover.py --go       one session at the prompt
    recover.py --judge    no session: the judge's word on the stored result, written beside it

What is sent: commands that read — `version`, `md.l`, `fatsize`, `printenv`, `crc32` — and one `fatload` of the file to
the scratch address at which the run script itself reads a card copy back. Nothing is written to the card or to the
PL, the prober is not started, and there is no `reset`. The session stops at the first thing that is not as wanted:

  - the status word is not the one after power-on (a802000b): the board was not switched off and on
  - the file is not 477,208 bytes, or its copy in RAM has not the crc32 the board gave for the result at the run
  - a reply that says U-Boot took an exception or the board started again; or no prompt

The copy is then pulled in pieces of 512 words. For each the board is asked for its own crc32 of the piece, and the
piece is asked for again, at most 20 times, until the host's copy has it; every repeat is recorded. In the end the whole
must have the crc32 of the run's record, and nothing a piece says decides that.

Stored beside this file: console.log (every byte sent and received), recover.json, result.bin; and, by --judge,
verdict.json: the judge of the run's set on the result, with the set kept beside the runs, as the run script would
have written it. Run from the root of the repository.

The session of 2026-12-28 was made with this file as commit e6e9792 has it, when it lay one directory higher
(evidence/bram_17_17A6/run02_recovered). The halted run and this directory were then set aside together
(halted_at_run02/); since then the two lines that find the repository and the halted run were changed, and nothing
else of the file."""
from __future__ import annotations

import json
import os
import re
import struct
import sys
import time
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "host" / "s1a_run.py").is_file())      # the repository, wherever under it this file lies
RUN = HERE.parent / "run02"                                                       # the halted run, beside this directory
STAGE, CARD_FILE, WORDS, CRC = "bram_17_2", "sb3232da.bin", 119302, "c4221b73"
ADDR = 0x11000000                                         # host/s1a_run.py, SCRATCH_ADDR
PIECE, PULLS, ASKS = 512, 20, 5
AFTER_POWER_ON = "a802000b"
VERSION = r"U-Boot 2026\.04-rc5-dirty \(Aug 01 2026 - 15:00:50 \+0100\)"


def plan() -> list[str]:
    n = 4 * WORDS
    return ["version", "md.l f800700c 1", f"fatsize mmc 0:1 {CARD_FILE}", "printenv filesize", f"fatload mmc 0:1 {ADDR:08x} {CARD_FILE}", f"crc32 {ADDR:08x} {n:x}",
            f"then {-(-WORDS // PIECE)} pieces of {PIECE} words: crc32 <address> <bytes>, md.l <address> <words>"]


def session() -> int:
    os.environ["SELFMAP_CONSOLE_LOG"] = str(HERE / "console.log")       # before the console is imported
    sys.path.insert(0, str(ROOT / "host"))
    from s1a_run import restart_seen, whole
    from uboot_console import UB
    rec = json.loads((RUN / "run.json").read_text())
    if (rec.get("card_file"), rec.get("board_crc32"), rec.get("result_words"), rec.get("card_verified")) != (CARD_FILE, CRC, WORDS, True):
        print("STOP: the record of the halted run does not name this file, this crc32 and this length, with the card's copy verified; nothing was sent"); return 1
    if (HERE / "result.bin").exists() or (HERE / "recover.json").exists():
        print("STOP: a result or a record of a recovery is stored here already; nothing was sent"); return 1
    out: dict = {"what": "the result of the halted run 2 of BRAM.17, read back from the card", "stage": STAGE, "card_file": CARD_FILE, "wanted_words": WORDS, "wanted_crc32": CRC,
                 "started": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.gmtime()), "address": f"{ADDR:08x}", "piece_words": PIECE, "pieces": 0, "repeated": [], "asked_again": []}
    u = UB()

    def stop(why: str) -> int:
        out["stop"] = why
        (HERE / "recover.json").write_text(json.dumps(out, indent=1) + "\n")
        for thing in (u.s, u.log):
            thing.close()
        print("STOP:", why, flush=True)
        return 1

    class Stopped(Exception):
        pass

    def do(cmd: str, timeout: float = 20) -> str:
        """A command sent once."""
        b, ok = u.cmd(cmd, timeout)
        text = b.decode("utf-8", "replace")
        if not ok:
            raise Stopped(f"no prompt after {cmd!r}")
        seen = restart_seen(cmd, text)
        if seen:
            raise Stopped(f"an exception or a restart at {cmd!r}: {seen!r}")
        return text

    def read(cmd: str, timeout: float = 20):
        """A `crc32` or an `md.l`, asked again while its reply is not whole — at most ASKS times in all."""
        for attempt in range(1, ASKS + 1):
            got = whole(cmd, do(cmd, timeout))
            if got is not None:
                return got
            out["asked_again"].append({"cmd": cmd, "attempt": attempt})
        raise Stopped(f"no whole reply to {cmd!r} in {ASKS} attempts")

    try:
        b, ok = u.interrupt()
        if not ok or not b.rstrip(b" ").endswith(b"Zynq>"):
            return stop("no `Zynq> ` prompt")
        if not re.search(VERSION, do("version")):
            return stop("`version` is not the card's U-Boot")
        (sts,) = read("md.l f800700c 1")
        out["int_sts"] = f"{sts:08x}"
        if out["int_sts"] != AFTER_POWER_ON:
            return stop(f"the status word reads {out['int_sts']}, not {AFTER_POWER_ON} as after power-on: the board was not switched off and on; nothing was loaded")
        do(f"fatsize mmc 0:1 {CARD_FILE}")
        m = re.search(r"filesize=([0-9a-f]+)", do("printenv filesize"))
        out["card_bytes"] = int(m.group(1), 16) if m else None
        if out["card_bytes"] != 4 * WORDS:
            return stop(f"the card's {CARD_FILE} is {out['card_bytes']} bytes, not {4 * WORDS}; nothing was loaded")
        m = re.search(r"(\d+) bytes read", do(f"fatload mmc 0:1 {ADDR:08x} {CARD_FILE}", 60))        # sent once: it writes memory
        if not m or int(m.group(1)) != 4 * WORDS:
            return stop("U-Boot did not report the file's length as read")
        out["ram_crc32"] = read(f"crc32 {ADDR:08x} {4 * WORDS:x}")
        if out["ram_crc32"] != CRC:
            return stop(f"the copy read from the card has crc32 {out['ram_crc32']}, not {CRC}; nothing was pulled")
        words: list[int] = []
        for k, at in enumerate(range(0, WORDS, PIECE)):
            n, addr = min(PIECE, WORDS - at), ADDR + 4 * at
            piece = read(f"crc32 {addr:08x} {4 * n:x}")
            for attempt in range(1, PULLS + 1):
                cmd = f"md.l {addr:08x} {n:x}"
                got = whole(cmd, do(cmd, 120))
                crc = None if got is None else f"{zlib.crc32(b''.join(struct.pack('<I', x) for x in got)) & 0xFFFFFFFF:08x}"
                if got is not None and crc == piece:
                    break
                out["repeated"].append({"piece": k, "attempt": attempt, "whole": got is not None, "crc32": crc, "board_crc32": piece})
            else:
                return stop(f"piece {k} could not be pulled whole in {PULLS} attempts")
            words += got
            out["pieces"] = k + 1
            if k % 20 == 19:
                print(f"  {k + 1} pieces, {len(out['repeated'])} repeated", flush=True)
        raw = b"".join(struct.pack("<I", x) for x in words)
        out["host_crc32"] = f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"
        if len(words) != WORDS or out["host_crc32"] != CRC:
            return stop(f"the pulled copy ({len(words)} words, crc32 {out['host_crc32']}) is not the board's, although each piece matched")
        if not re.search(VERSION, do("version")):
            return stop("`version` at the end is not the card's U-Boot")
    except Stopped as e:
        return stop(str(e))
    (HERE / "result.bin").write_bytes(raw)
    out["ended"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.gmtime())
    (HERE / "recover.json").write_text(json.dumps(out, indent=1) + "\n")
    for thing in (u.s, u.log):
        thing.close()
    print(f"STORED: result.bin, {len(words)} words, crc32 {out['host_crc32']}; {out['pieces']} pieces, {len(out['repeated'])} repeated, {len(out['asked_again'])} replies asked again", flush=True)
    return 0


def judge() -> int:
    sys.path.insert(0, str(ROOT / "host"))
    import s1a_run
    raw = (HERE / "result.bin").read_bytes()
    kept = json.loads((RUN.parent / f"expected_{STAGE}.json").read_text())
    known = s1a_run.known_for(STAGE)
    exp = s1a_run.with_cor1(STAGE, kept, known)
    verdict = s1a_run.STAGES[STAGE]["judge"].judge(list(struct.unpack("<%dI" % (len(raw) // 4), raw)), known, s1a_run.planned_words(exp))
    (HERE / "verdict.json").write_text(json.dumps(verdict, indent=1) + "\n")
    print("verdict.json is written")
    return 0


def main(argv: list[str]) -> int:
    if argv[1:] == ["--go"]:
        return session()
    if argv[1:] == ["--judge"]:
        return judge()
    if argv[1:]:
        print(__doc__); return 2
    for line in plan():
        print("  " + line)
    print("\nnothing was sent")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
