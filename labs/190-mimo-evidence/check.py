import unittest

from run import geometry, infer_heads, prefix, tables


class EvidenceTests(unittest.TestCase):
    def test_reported_shapes_and_arithmetic(self):
        for edition, heads, full, local, ratio in [
            ("v25", (4, 8), 94371840, 25559040, "61/464"),
            ("pro", (8, 8), 209715200, 39321600, "19/112"),
        ]:
            g = geometry(edition, 4096)
            self.assertEqual(tuple(g["kv_heads"][k] for k in ("GA", "SWA")), heads)
            self.assertEqual((g["global_bytes"], g["window_bytes"], g["fraction"]), (full, local, ratio))
            self.assertEqual(geometry(edition, 128)["fraction"], "1")
            self.assertEqual(geometry(edition, 129)["window_bytes"], local)
            self.assertEqual(geometry(edition, 1048576)["window_bytes"], local)
            self.assertEqual(geometry(edition, 4096, 3, 4)["total_bytes"], 6 * (full + local))
            self.assertIsNone(geometry(edition, 0)["fraction"])

    def test_invalid_inputs(self):
        for args in [("v25", -1), ("pro", 1048577), ("v25", 1, 0), ("v25", 1, 1, 3)]:
            with self.assertRaises(ValueError):
                geometry(*args)
        for rows in (12288, 13569):
            with self.assertRaises(ValueError):
                infer_heads(rows, 64, 192, 128)

    def test_history_and_teacher_condition(self):
        a, b, c = prefix(3)
        self.assertEqual([t["token"] for t in a["student_tokens"]], ["更正版", "18点"])
        self.assertEqual(a["student_tokens"][0]["teacher_p"], .05)
        self.assertEqual(b["fixed_prefix"][1]["text"], "原版 16点")
        self.assertEqual(c["fixed_prefix"][3]["text"], "更正版 18点")
        for seed in range(32):
            for turn, baseline in zip(prefix(seed), (a, b, c)):
                self.assertEqual(turn["fixed_prefix"], baseline["fixed_prefix"])
                version, hour = turn["student_tokens"]
                p18 = .95 if version["token"] == "更正版" else .10
                self.assertAlmostEqual(hour["teacher_p"], p18 if hour["token"] == "18点" else 1 - p18)

    def test_denominators(self):
        data = tables()
        self.assertEqual(data["from_displayed_counts"], dict(visual_of_all="27.39%",
                         loss_within_visual="44.34%", visual_of_all_loss="34.56%", loss_within_all="35.14%"))
        rows = data["score_differences"]
        self.assertEqual(rows["OfficeQA Pro"]["sft_minus_base_pp"], "10.5")
        self.assertEqual(rows["MiMo Visual Coding (mini)"]["domain_rl_minus_sft_pp"], "8.4")


if __name__ == "__main__":
    unittest.main()
