"""The card's file sb01c6e6.bin, which no stored record names (docs/bram_plan.md, sections 27 and 29): judged as each
share of S2.2 by the judge of S2.2, with the set kept beside the runs of 2026-11-22, and held to the stored first run.
Run from the root of the tree; reads stored files only; prints what `sb01c6e6_judged.json` holds."""
import hashlib, json, struct, sys, zlib
from pathlib import Path
sys.path.insert(0, "host")
import s1a_run, s2_2_chain as C, s2_2_judge, s2_2_shares  # noqa: E402

HERE = Path(__file__).resolve().parent
RUNS = Path("evidence/s2_2_17A6_2026-11-22")
raw = (HERE / "sb01c6e6.bin").read_bytes()
words = list(struct.unpack("<%dI" % (len(raw) // 4), raw))
known = s1a_run.known_for(C.STAGE)
base = json.loads((RUNS / "expected_s2_2.json").read_text())
out = {"file": "sb01c6e6.bin", "bytes": len(raw), "words": len(words), "crc32": "%08x" % zlib.crc32(raw), "sha256": hashlib.sha256(raw).hexdigest(),
       "the_name_as_a_time": "2026-11-21T16:29:26Z", "judged_with": "host/s2_2_judge.py, the set " + str(RUNS / "expected_s2_2.json"), "as_share": []}
for k in range(len(s2_2_shares.shares(known["census"], s2_2_shares.LIST_MAX))):
    v = json.loads(json.dumps(s2_2_judge.judge(words, known, s1a_run.planned_words(s1a_run.with_share(C.STAGE, base, k, known["census"], s2_2_shares.LIST_MAX)))))
    out["as_share"].append({"share": k, "verdict": v["verdict"], "problems": len(v["problems"]), "the_first": v["problems"][:1]})
    if v["verdict"] == "PASS":
        stored = json.loads((RUNS / f"run{k:02d}" / "verdict.json").read_text())
        unlike = sorted(key for key in stored if stored[key] != v.get(key))
        fields = sorted({f for a, b in zip(v["records"], stored["records"]) for f in a if a[f] != b.get(f)})
        other = struct.unpack("<%dI" % len(words), (RUNS / f"run{k:02d}" / "result.bin").read_bytes())
        out["as_the_passing_share"] = {"share": k, "header": v["header"], "pl": v["pl"], "registers": v["registers"], "bit_5": v["bit_5"], "finding": v["finding"],
                                       "records": len(v["records"]),
                                       "held_to_the_stored_run": {"run": f"run{k:02d}", "words_unlike": sum(a != b for a, b in zip(words, other)), "parts_of_the_verdict_unlike": unlike,
                                                                  "fields_of_the_records_unlike": fields, "pl_of_the_stored_run": stored["pl"]}}
print(json.dumps(out, indent=1))
