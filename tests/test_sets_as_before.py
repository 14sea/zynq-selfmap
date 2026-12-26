"""The sets of the build, held to what they were before the image of BRAM.15 (docs/bram_plan.md, section 51.8).

A set names the image by three words. Every other word of every set the build held before that image was changed is
what it was: the list was stored on the tree before the change (evidence/host_checks/sets_2026-12-26_before_bram_15.json),
one sha256 a set, of the set without those three words. That holds of the sets of BRAM.14 too: the step was never
run and is made again with what a write to block type 1 needs (section 48.5), but under sets of another name
(bram_14p_NN, host/bramp_states.py), and the sets BRAM.11 built for it stand as they were (section 53)."""
from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import build_ready  # noqa: E402

BUILD = ROOT / "build" / "prober"
STORED = ROOT / "evidence" / "host_checks" / "sets_2026-12-26_before_bram_15.json"
OF_THE_IMAGE = ("image_sha256", "image_crc32", "image_bytes")


def without_the_image(text: str) -> str:
    d = json.loads(text)
    return hashlib.sha256(json.dumps({k: v for k, v in d.items() if k not in OF_THE_IMAGE}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class TheSetsAsBefore(unittest.TestCase):
    def test_the_list_is_of_285_sets_and_names_the_image_they_were_made_with(self) -> None:
        stored = json.loads(STORED.read_text())
        self.assertEqual(len(stored["sets"]), 285)
        self.assertEqual(stored["image_sha256"], "0276edae19fe4f4b490b3604577b677b60bcb0e34501569da0fe8ded0c2186d3")
        self.assertEqual(hashlib.sha256(STORED.read_bytes()).hexdigest(), "9a6c7b83e41cfa7f0190bd72f5864048b457adee45046744178832362ec520f9", "the list itself is not written again")
        self.assertEqual([n for n in (f"expected_bram_14_{k:02d}.json" for k in range(15)) if n not in stored["sets"]], [], "the sets of the step that is made again are in the list")

    def test_every_set_of_the_list_is_in_the_build_and_is_what_it_was_but_for_the_image(self) -> None:
        build_ready.ready()
        stored = json.loads(STORED.read_text())["sets"]
        other = []
        for name, was in sorted(stored.items()):
            f = BUILD / name
            if not f.is_file():
                other.append(f"{name}: not in the build")
            elif without_the_image(f.read_text()) != was:
                other.append(f"{name}: another set than it was")
        self.assertEqual(other, [])

    def test_a_word_that_is_not_of_the_image_changes_the_sum_and_a_word_of_the_image_does_not(self) -> None:
        a = {"image_sha256": "aa", "image_crc32": "bb", "image_bytes": 1, "params": ["00000001"], "stage": "x"}
        same = without_the_image(json.dumps(a))
        self.assertEqual(without_the_image(json.dumps(dict(a, image_sha256="cc", image_crc32="dd", image_bytes=2))), same)
        self.assertEqual(without_the_image(json.dumps(dict(reversed(list(a.items()))))), same, "the order of the words is nothing")
        for k, v in (("params", ["00000002"]), ("stage", "y"), ("image", "prober.bin"), ("more", 0)):
            self.assertNotEqual(without_the_image(json.dumps(dict(a, **{k: v}))), same, k)


if __name__ == "__main__":
    unittest.main()
