from pathlib import Path
import copy
import json
import tempfile
import unittest
import torch
from generate_v1 import sample_one, utf8_view, validate_plan, generate
from train_v1 import HERE


class Constant(torch.nn.Module):
    def __init__(self, chosen=None, forbidden=False):
        super().__init__()
        self.context = 4
        logits = torch.zeros(259, dtype=torch.float64)
        if chosen is not None:
            logits.fill_(-1e6)
            logits[chosen] = 1e6
        if forbidden:
            logits[[256, 258]] = 1e9
        self.register_buffer("logits", logits)
    def forward(self, ids):
        return self.logits.expand(ids.shape[0], ids.shape[1], -1)


class GenerateTests(unittest.TestCase):
    def test_eos_stops_without_appending_byte_or_padding(self):
        result, raw = sample_one(Constant(257), {"id": "a", "text": "", "sampling_seed": 1}, 1., 32)
        self.assertEqual(result["sampled_ids"], [257])
        self.assertEqual(result["stop_reason"], "eos")
        self.assertEqual(raw, b"")
        self.assertEqual(result["trace"][0]["input_ids"], [256])

    def test_bos_pad_are_suppressed_and_probability_roles_differ(self):
        model = Constant(65, forbidden=True)
        result, raw = sample_one(model, {"id": "a", "text": "x", "sampling_seed": 2}, 1., 3)
        self.assertEqual(raw, b"AAA")
        self.assertEqual(result["stop_reason"], "step_budget")
        self.assertTrue(model.training)
        self.assertEqual(result["trace"][0]["sampling_probability"], 1)
        self.assertEqual(result["trace"][0]["unrestricted_model_probability"], 0)

    def test_cropped_history_is_exact_and_can_begin_inside_utf8(self):
        prompt = {"id": "a", "text": "中🙂", "sampling_seed": 3}
        result, raw = sample_one(Constant(65), prompt, 1., 6)
        history = [256, *prompt["text"].encode()]
        for row in result["trace"]:
            self.assertEqual(row["input_ids"], history[-4:])
            self.assertEqual(row["dropped_history_tokens"], len(history)-4)
            history.append(65)
        self.assertEqual(raw, b"A"*6)
        self.assertEqual(result["prompt_bytes"], 7)

    def test_strict_utf8_is_not_replaced_silently(self):
        good = utf8_view("🙂".encode())
        self.assertTrue(good["valid_utf8"])
        self.assertEqual(good["strict_text"], "🙂")
        for raw in [b"\xff", b"\xe4\xb8", b"\x80A"]:
            bad = utf8_view(raw)
            self.assertFalse(bad["valid_utf8"])
            self.assertIsNone(bad["strict_text"])
            self.assertIn("\ufffd", bad["replacement_preview"])
            self.assertIsNotNone(bad["decode_error"])

    def test_sampling_replays_without_global_rng_dependency(self):
        model = Constant()
        prompt = {"id": "a", "text": "", "sampling_seed": 21}
        first, _ = sample_one(model, prompt, 1., 16)
        torch.rand(97)
        second, _ = sample_one(model, prompt, 1., 16)
        self.assertEqual(first, second)

    def test_invalid_plan_and_checkpoint_do_not_create_output(self):
        plan = json.loads((HERE/"generation-plan-v1.json").read_bytes())
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root/"plan.json"
            cases = [lambda p: p.update(temperature=True), lambda p: p.update(temperature=0),
                     lambda p: p.update(max_new_tokens=True), lambda p: p.update(max_new_tokens=0),
                     lambda p: p["prompts"].append(copy.deepcopy(p["prompts"][0])),
                     lambda p: p["prompts"][0].update(id="../escape")]
            for mutate in cases:
                bad = copy.deepcopy(plan)
                mutate(bad)
                path.write_text(json.dumps(bad), encoding="utf-8")
                with self.assertRaises(ValueError):
                    validate_plan(path)
            path.write_text(json.dumps(plan), encoding="utf-8")
            ckpt = root/"not-a-checkpoint.pt"
            ckpt.write_bytes(b"original test")
            with self.assertRaisesRegex(ValueError, "identity mismatch"):
                generate(ckpt, "0"*64, path, root/"output")
            self.assertFalse((root/"output").exists())

    def test_nonfinite_logits_rejected_and_mode_restored(self):
        model = Constant()
        model.logits[0] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite 259-class"):
            sample_one(model, {"id": "a", "text": "", "sampling_seed": 1}, 1., 3)
        self.assertTrue(model.training)


if __name__ == "__main__":
    unittest.main()
