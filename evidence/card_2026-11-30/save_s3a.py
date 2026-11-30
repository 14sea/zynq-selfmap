"""One session at the prompt: put build/pl/s3a.bit on the card and read it back (docs/s3_plan.md, sections 19 and 21). Loads nothing into
the PL and resets nothing. As evidence/card_2026-11-24/save_s2b.py did for s2b; the three designs that are on the card already are read
back afterwards."""
import hashlib, re, sys, zlib
sys.path.insert(0, "host")
from uboot_console import UB
from s1a_run import ymodem_send, restart_seen
PATH = "build/pl/s3a.bit"; raw = open(PATH, "rb").read()
assert hashlib.sha256(raw).hexdigest() == "bd18bf9a313fbe1005dbad90c6669818646098f489d25a74ec7bcff30b321ddc" and len(raw) == 2083859
N = len(raw); CRC = f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"; print("file", N, f"{N:x}", CRC, flush=True)
assert CRC == "7ef4c63f"
u = UB()
def stop(why): print("STOP:", why, flush=True); sys.exit(1)
def do(cmd, want=None, timeout=20):
    b, ok = u.cmd(cmd, timeout); t = b.decode("utf-8", "replace")
    print("---", cmd, "|", " / ".join(x for x in t.replace("\r", "").split("\n")[1:] if x.strip())[:300], flush=True)
    if not ok: stop(f"no prompt after {cmd!r}")
    if restart_seen(cmd, t): stop(f"exception or restart at {cmd!r}")
    if want and not re.search(want, t): stop(f"{cmd!r}: wanted {want!r}")
    return t
b, ok = u.interrupt()
if not ok or not b.rstrip(b" ").endswith(b"Zynq>"): stop("no `Zynq> ` prompt")
do("version", r"U-Boot 2026\.04-rc5-dirty \(Aug 01 2026 - 15:00:50 \+0100\)")
before = re.search(r"f800700c: ([0-9a-f]{8})", do("md.l f800700c 1", r"f800700c: [0-9a-f]{8}")).group(1)
t = do("fatload mmc 0:1 11000000 s3a.bit")                 # a file that is not there: "Failed to load"
if re.search(r"\d+ bytes read", t): stop("the card already has a file s3a.bit")
b, ok = ymodem_send(u, "loady 04000000", PATH); t = b.decode("utf-8", "replace")
print("--- loady 04000000 |", " / ".join(x for x in t.replace("\r", "").split("\n") if x.strip())[-300:], flush=True)
if not ok: stop("no prompt after the transfer")
if restart_seen("loady 04000000", t): stop("exception or restart at the transfer")
if not re.search(rf"= {N} Bytes", t): stop("the transfer did not report the file's size")
do(f"crc32 04000000 {N:x}", rf"==> {CRC}")
do(f"fatwrite mmc 0:1 04000000 s3a.bit {N:x}", rf"{N} bytes written")
do("mmc rescan")
do("mw.l 11000000 0 1000")
do("fatload mmc 0:1 11000000 s3a.bit", rf"{N} bytes read")
do(f"crc32 11000000 {N:x}", rf"==> {CRC}")
do("fatload mmc 0:1 11000000 s2b.bit", r"2083859 bytes read")       # the three designs on the card before are still what they were
do("crc32 11000000 1fcc13", r"==> 15045cfc")
do("fatload mmc 0:1 11000000 s2a.bit", r"2083859 bytes read")
do("crc32 11000000 1fcc13", r"==> 6a1efe06")
do("fatload mmc 0:1 11000000 carrier.bit", r"2083863 bytes read")
do("crc32 11000000 1fcc17", r"==> 72887bf4")
after = re.search(r"f800700c: ([0-9a-f]{8})", do("md.l f800700c 1", r"f800700c: [0-9a-f]{8}")).group(1)
do("version", r"U-Boot 2026\.04")
print("DONE: status before", before, "after", after, flush=True)
