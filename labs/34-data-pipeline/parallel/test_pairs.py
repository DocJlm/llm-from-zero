from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import pairs


class PairingTests(TestCase):
    def setUp(self):
        cards = json.loads((pairs.HERE/"cards.json").read_bytes())
        self.left = cards["checks"]
        self.right = self.left[1:] + self.left[:1]
        self.assertEqual(cards["export"], [2,3,4,5,6,1])

    def test_three_kinds_of_equality(self):
        trial = pairs.demo()
        self.assertEqual([trial["position"][s] for s in ("word","label","id")], [0,0,0])
        self.assertEqual(trial["by_id"], {"rows":[6,1,2,3,4,5],"word":6,"label":6,"id":6})
        choices = trial["same_words"]
        self.assertEqual(len(choices), 6)
        self.assertEqual(len({tuple(r["rows"]) for r in choices}), 6)
        self.assertTrue(all(r["word"] == 6 for r in choices))
        self.assertEqual(Counter(r["id"] for r in choices), {3:2, 4:3, 6:1})
        self.assertEqual(Counter(r["label"] for r in choices), {4:4, 6:2})

    def test_identity_survives_reordering(self):
        for k in range(6):
            shifted = self.left[k:] + self.left[:k]
            order = pairs.align(self.left, shifted, "id")
            self.assertEqual(order, [(i-k)%6 for i in range(6)])
        self.assertEqual(pairs.score(self.left,self.right,[3,0,1,2,5,4])["id"], 4)

    def test_missing_extra_and_ambiguous_ids(self):
        for right in [self.right[1:], self.right + [{"id":"extra"}], self.right + self.right[:1]]:
            with self.assertRaises(ValueError):
                pairs.align(self.left, right, "id")
        with self.assertRaises(ValueError):
            pairs.align(self.left, self.right, "word")
        with self.assertRaises(ValueError):
            pairs.score(self.left, self.right, [0,0,1,2,3,4])

    def test_row_count_is_not_distinct_count(self):
        demo = pairs.demo()
        self.assertEqual(demo["word_overlap"], {"rows":4, "keys":2})
        self.assertEqual(demo["pair_overlap"], {"rows":3, "keys":2})
        self.assertEqual(pairs.overlap(["a","a"],["a","a","a"]), {"rows":3, "keys":1})

    def test_compare_lengths_after_cleaning(self):
        self.assertEqual(pairs.clean_english("up-date (test)."), "update .")
        self.assertEqual(pairs.clean_chinese("Ａ（旁白）_ 乙！"), "A乙 !")
        rows = {"raw.en":["x","x","x","(silence)"],"raw.zh":["甲"*9,"甲"*10,"甲"*8+"。","乙"]}
        self.assertEqual(list(pairs.cleaned(rows)), [("x","甲"*9)])
        with self.assertRaises(ValueError):
            list(pairs.cleaned({"raw.en":["x"],"raw.zh":[]}))

    def test_unexpected_bytes_refused_before_opening(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.tgz"
            path.write_bytes(b"not a dataset")
            with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
                pairs.read_members(path, "test_a", ["test/test.en"])
