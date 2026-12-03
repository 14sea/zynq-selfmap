"""One session at the prompt: put build/pl/s3b.bit on the card and read it back (docs/s3_plan.md, section 43 point 10: the first of S3.4's
four words, given by the owner on 2026-12-03). Loads nothing into the PL and resets nothing. As evidence/card_2026-11-30/save_s3a.py did for
s3a; the four designs that are on the card already are read back afterwards."""
import hashlib, re, sys, zlib
sys.path.insert(0, "host")
from uboot_console import UB
from s1a_run import ymodem_send, restart_seen
PATH = "build/pl/s3b.bit"; raw = open(PATH, "rb").read()
assert hashlib.sha256(raw).hexdigest() == "ec1debe89e5ea003e4c7a1343309efed6efe85626806b4cd44693c54efdea16d" and len(raw) == 2083859
N = len(raw); CRC = f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}"; print("file", N, f"{N:x}", CRC, flush=True)
assert CRC == "70b91887"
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
t = do("fatload mmc 0:1 11000000 s3b.bit")                 # a file that is not there: "Failed to load"
if re.search(r"\d+ bytes read", t): stop("the card already has a file s3b.bit")
b, ok = ymodem_send(u, "loady 04000000", PATH); t = b.decode("utf-8", "replace")
print("--- loady 04000000 |", " / ".join(x for x in t.replace("\r", "").split("\n") if x.strip())[-300:], flush=True)
if not ok: stop("no prompt after the transfer")
if restart_seen("loady 04000000", t): stop("exception or restart at the transfer")
if not re.search(rf"= {N} Bytes", t): stop("the transfer did not report the file's size")
do(f"crc32 04000000 {N:x}", rf"==> {CRC}")
do(f"fatwrite mmc 0:1 04000000 s3b.bit {N:x}", rf"{N} bytes written")
do("mmc rescan")
do("mw.l 11000000 0 1000")
do("fatload mmc 0:1 11000000 s3b.bit", rf"{N} bytes read")
do(f"crc32 11000000 {N:x}", rf"==> {CRC}")
do("fatload mmc 0:1 11000000 s3a.bit", r"2083859 bytes read")       # the four designs on the card before are still what they were
do("crc32 11000000 1fcc13", r"==> 7ef4c63f")
do("fatload mmc 0:1 11000000 s2b.bit", r"2083859 bytes read")
do("crc32 11000000 1fcc13", r"==> 15045cfc")
do("fatload mmc 0:1 11000000 s2a.bit", r"2083859 bytes read")
do("crc32 11000000 1fcc13", r"==> 6a1efe06")
do("fatload mmc 0:1 11000000 carrier.bit", r"2083863 bytes read")
do("crc32 11000000 1fcc17", r"==> 72887bf4")
after = re.search(r"f800700c: ([0-9a-f]{8})", do("md.l f800700c 1", r"f800700c: [0-9a-f]{8}")).group(1)
do("version", r"U-Boot 2026\.04")
print("DONE: status before", before, "after", after, flush=True)
