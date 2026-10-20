"""Preflight: no optimizer steps. Synthetic gradient probes are not training runs."""
from pathlib import Path
import copy
import unittest
import torch
from torch.nn import functional as F
from task_v1 import cpu_example
from cpu_model_v1 import Decoder, adapt, base_weights, tensor_digest
from cpu_train_v1 import OrderStream, batch, plans, rows, verify_prepared

HERE = Path(__file__).resolve().parent
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)
PLAN, EXECUTION = plans()
PREPARED = verify_prepared(HERE / "results/data-stage-v1/prepared")


class CPUChecks(unittest.TestCase):
    def model(self):
        torch.manual_seed(123)
        return Decoder(PLAN["model"]).float()

    def test_01_shapes_zero_B_and_frozen_gradient(self):
        model = self.model()
        self.assertEqual(sum(p.numel() for p in model.parameters()), 50144)
        ids = torch.tensor([[256, 65, 66, 67]])
        before = model(ids).detach()
        original = tensor_digest(base_weights(model))
        modules = adapt(model, PLAN["lora"], 217084)
        self.assertEqual(len(modules), 8)
        self.assertEqual(sum(p.numel() for p in model.parameters() if p.requires_grad), 4096)
        self.assertTrue(torch.equal(before, model(ids)))
        model(ids)[0, -1, 68].backward()
        for name, parameter in model.named_parameters():
            if name.endswith(".lora_A"):
                self.assertEqual(int(torch.count_nonzero(parameter.grad)), 0)
            elif name.endswith(".lora_B"):
                self.assertGreater(int(torch.count_nonzero(parameter.grad)), 0)
            else:
                self.assertIsNone(parameter.grad)
        self.assertEqual(tensor_digest(base_weights(model)), original)

    def test_02_independent_A_and_effective_merge(self):
        model = self.model()
        duplicate = copy.deepcopy(model)
        adapt(model, PLAN["lora"], 92)
        adapt(duplicate, PLAN["lora"], 92)
        self.assertEqual(tensor_digest(model.state_dict()), tensor_digest(duplicate.state_dict()))
        with torch.no_grad():
            for name, p in model.named_parameters():
                if name.endswith(".lora_B"):
                    p.fill_(.01)
        merged = self.model()
        weights = base_weights(model)
        for name, module in model.named_modules():
            if hasattr(module, "lora_A"):
                weights[name + ".weight"] += module.scale * module.lora_B.detach() @ module.lora_A.detach()
        merged.load_state_dict(weights)
        x = torch.tensor([[256, 40, 11, 78, 93, 257]])
        torch.testing.assert_close(model(x), merged(x), atol=2e-6, rtol=2e-6)

    def test_03_right_padding_and_label_boundary(self):
        samples = rows(PREPARED, "cpu-old-train")[:3:2]
        model = self.model().double()
        x, y, count = batch(samples)
        combined = model(x).detach()
        for i, sample in enumerate(samples):
            encoded = cpu_example(sample)
            length = len(encoded["input_ids"])
            individual = model(torch.tensor([encoded["input_ids"]])).detach()[0]
            torch.testing.assert_close(combined[i, :length], individual, atol=1e-12, rtol=1e-12)
            self.assertTrue(bool((y[i, length:] == -100).all()))
            self.assertEqual(int((y[i] != -100).sum()), len(sample["answer"].encode())+1)
        self.assertEqual(count, sum(len(r["answer"].encode())+1 for r in samples))

    def test_04_global_target_denominator_matches_microbatches(self):
        samples = rows(PREPARED, "cpu-old-train")[:3:2]
        joint = self.model().double()
        separate = copy.deepcopy(joint)
        x, y, total = batch(samples)
        (F.cross_entropy(joint(x).reshape(-1, 259), y.reshape(-1), reduction="sum", ignore_index=-100)/total).backward()
        for sample in samples:
            sx, sy, _ = batch([sample])
            (F.cross_entropy(separate(sx).reshape(-1, 259), sy.reshape(-1), reduction="sum", ignore_index=-100)/total).backward()
        for a, b in zip(joint.parameters(), separate.parameters()):
            torch.testing.assert_close(a.grad, b.grad, atol=1e-11, rtol=1e-9)

    def test_05_sampler_resume_and_no_alias(self):
        original = OrderStream(48, 1708001)
        for _ in range(7):
            original.take(8)
        snapshot = original.state()
        saved_order = snapshot["order"].copy()
        restored = OrderStream(48, 0)
        restored.restore(snapshot)
        self.assertEqual(original.take(8), restored.take(8))
        self.assertEqual(snapshot["order"], saved_order)
        bad = copy.deepcopy(snapshot); bad["order"][1] = bad["order"][0]
        with self.assertRaises(ValueError):
            restored.restore(bad)
        bad = copy.deepcopy(snapshot); bad["cursor"] = 49
        with self.assertRaises(ValueError):
            restored.restore(bad)

    def test_06_nonfinite_gradient_fails(self):
        p = torch.nn.Parameter(torch.ones(2))
        p.grad = torch.tensor([float("inf"), 1.0])
        with self.assertRaises(RuntimeError):
            torch.nn.utils.clip_grad_norm_([p], 1, error_if_nonfinite=True, foreach=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
