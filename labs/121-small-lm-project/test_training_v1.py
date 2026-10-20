import copy
import math
import unittest
import torch
from model_v1 import Decoder, expected_parameters
from prepare_v1 import load
from train_v1 import HERE, learning_rate, evaluate, baseline_scores, sample_batch


class TrainingPreflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        cls.config = load((HERE/"profiles-v1.json").read_bytes())
        cls.profile = cls.config["profiles"]["cpu_mechanism"]

    def test_parameter_count_and_tie(self):
        for name, expected in [("cpu_mechanism", 34784), ("single_gpu_research", 4870912)]:
            profile = self.config["profiles"][name]
            model = Decoder(profile)
            self.assertEqual(sum(p.numel() for p in model.parameters()), expected)
            self.assertEqual(expected_parameters(profile), expected)
            self.assertNotIn("head.weight", model.state_dict())
            self.assertEqual(len(list(model.parameters())), len({id(p) for p in model.parameters()}))

    def test_future_tokens_do_not_change_past_logits_or_gradients(self):
        torch.manual_seed(17)
        model = Decoder(self.profile)
        first = torch.tensor([[256, 10, 11, 12, 13, 14, 15, 16]])
        changed = first.clone()
        changed[:, 4:] = torch.tensor([20, 21, 22, 23])
        a, b = model(first), model(changed)
        self.assertTrue(torch.equal(a[:, :4], b[:, :4]))
        self.assertGreater((a[:, 4:]-b[:, 4:]).abs().max().item(), 0)
        a[:, :4, 7].sum().backward()
        self.assertEqual(model.positions.weight.grad[4:].abs().max().item(), 0)
        self.assertGreater(model.positions.weight.grad[:4].abs().max().item(), 0)

    def test_schedule_boundaries(self):
        for profile in self.config["profiles"].values():
            values = [learning_rate(i, profile, self.config["optimizer"]) for i in range(1, profile["updates"]+1)]
            warmup = profile["warmup_updates"]
            self.assertAlmostEqual(values[0], .0003/warmup)
            self.assertAlmostEqual(values[warmup-1], .0003)
            self.assertAlmostEqual(values[-1], profile["minimum_lr"])
            self.assertTrue(all(a <= b for a, b in zip(values[:warmup-1], values[1:warmup])))
            self.assertTrue(all(a >= b for a, b in zip(values[warmup-1:-1], values[warmup:])))
        for invalid in [0, 13, True]:
            with self.assertRaises(ValueError):
                learning_rate(invalid, self.profile, self.config["optimizer"])

    def test_byte_eos_and_rng_accounting(self):
        torch.manual_seed(19)
        model = Decoder(self.profile)
        docs = [{"id": "unicode", "text": "中🙂é"}]
        before = torch.get_rng_state().clone()
        result = evaluate(model, docs, 2)
        self.assertEqual(result["bytes"], 9)
        self.assertEqual(result["eos"], 1)
        self.assertTrue(model.training)
        self.assertTrue(torch.equal(before, torch.get_rng_state()))
        base = baseline_scores(docs, docs)
        self.assertEqual(base["estimator"]["denominator"], 9+1+259)
        self.assertEqual(base["estimator"]["counts"][256], 0)
        self.assertEqual(base["estimator"]["counts"][257], 1)
        self.assertEqual(base["estimator"]["counts"][258], 0)
        self.assertAlmostEqual(base["uniform259"]["byte_bpb"], math.log2(259))

    def test_sampling_generator_is_separate_and_replayable(self):
        stream = torch.arange(128, dtype=torch.long)
        g = torch.Generator().manual_seed(101)
        state = g.get_state()
        a = sample_batch(stream, self.profile, g)
        torch.rand(37)
        g.set_state(state)
        b = sample_batch(stream, self.profile, g)
        self.assertTrue(torch.equal(a[0], b[0]))
        self.assertTrue(torch.equal(a[1], b[1]))
        self.assertEqual(a[2], b[2])
        self.assertTrue(torch.equal(a[1]-a[0], torch.ones_like(a[0])))
        self.assertTrue(all(0 <= start <= len(stream)-self.profile["context"]-1 for start in a[2]))


if __name__ == "__main__":
    unittest.main()
