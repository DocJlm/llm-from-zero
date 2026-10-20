from pathlib import Path
import copy
import json
import math
import tempfile
import unittest
import torch
from torch.nn import functional as F
from model_v1 import Decoder
from train_v1 import HERE, evaluate
from train_distributed_v1 import resolve_profile, validation_score, tensor_digest, verify_distinct_training_streams


class DistributedContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)
        cls.profile, cls.optimizer, _ = resolve_profile("cpu_ddp_check", None, "0"*64)

    def test_equal_target_rank_means_and_accumulation_match_global_mean(self):
        # This is single-process arithmetic, not a substitute for actual DDP communications.
        torch.manual_seed(21)
        model = Decoder(self.profile)
        reference = copy.deepcopy(model)
        batches = [torch.randint(0, 258, (2, 9)) for _ in range(4)]
        gradients = []
        for rank in range(2):
            local = copy.deepcopy(model)
            for batch in batches[rank*2:rank*2+2]:
                loss = F.cross_entropy(local(batch[:, :-1]).reshape(-1, 259), batch[:, 1:].reshape(-1))
                (loss/2).backward()
            gradients.append([p.grad.clone() for p in local.parameters()])
        all_data = torch.cat(batches)
        F.cross_entropy(reference(all_data[:, :-1]).reshape(-1, 259), all_data[:, 1:].reshape(-1)).backward()
        max_difference = 0
        for left, right, p in zip(gradients[0], gradients[1], reference.parameters(), strict=True):
            mean = (left+right)/2
            self.assertTrue(torch.allclose(mean, p.grad, atol=2e-6, rtol=2e-5))
            max_difference = max(max_difference, (mean-p.grad).abs().max().item())
        self.assertGreater(max(p.grad.abs().max().item() for p in reference.parameters()), .001)
        self.assertFalse(torch.allclose(gradients[0][0]+gradients[1][0], reference.tokens.weight.grad, atol=2e-6, rtol=2e-5))

    def test_device_scorer_matches_existing_cpu_counts_and_values(self):
        torch.manual_seed(17)
        model = Decoder(self.profile)
        docs = [{"id": "unicode", "text": "中🙂é\nA"}]
        old = evaluate(model, docs, 8)
        new = validation_score(model, docs, 8, torch.device("cpu"))
        for key in new:
            self.assertEqual(old[key], new[key])
        self.assertTrue(model.training)

    def test_digest_detects_values_dtype_shape_and_optimizer_values(self):
        original = {"x": torch.tensor([1., 2.]), "state": {"step": 2}}
        self.assertEqual(tensor_digest(original), tensor_digest(copy.deepcopy(original)))
        for value in [torch.tensor([1., 3.]), torch.tensor([[1., 2.]]), torch.tensor([1., 2.], dtype=torch.float64)]:
            self.assertNotEqual(tensor_digest(original), tensor_digest({"x": value, "state": {"step": 2}}))
        self.assertNotEqual(tensor_digest(original), tensor_digest({"x": original["x"], "state": {"step": 3}}))

    def test_profiles_preserve_global_work_and_purpose_boundaries(self):
        a, _, _ = resolve_profile("single_gpu_research", None, "0"*64)
        b, _, _ = resolve_profile("four_gpu_research", None, "0"*64)
        for p in [a, b, self.profile]:
            self.assertEqual(p["world_size"]*p["micro_batch_per_rank"]*p["accumulation"]*p["context"], p["targets_per_update"])
        self.assertEqual(a["target_presentations"], b["target_presentations"])
        with self.assertRaises(ValueError):
            resolve_profile("cpu_ddp_check", None, "0"*64, "research")
        with self.assertRaises(ValueError):
            resolve_profile("single_gpu_research", None, "0"*64, "research")
        with self.assertRaises(ValueError):
            resolve_profile("single_gpu_research", "unused", "0"*64, "engineering")

    def test_research_requires_matching_material_and_distinct_conditions(self):
        from train_v1 import sha
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/"study.json"
            material = {"schema": "small-lm-public-study-material-v1", "prepared_manifest_sha256": "1"*64,
                        "source_lock_sha256": sha((HERE/"source-lock-v1.json").read_bytes()),
                        "effect_comparison_enabled": False, "arms_identical_token_streams": True}
            p.write_text(json.dumps(material), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "degenerate"):
                resolve_profile("single_gpu_research", p, "1"*64, "research")
            with self.assertRaisesRegex(ValueError, "identity"):
                resolve_profile("single_gpu_research", p, "2"*64, "research")
            material.update(effect_comparison_enabled=True, arms_identical_token_streams=False)
            p.write_text(json.dumps(material), encoding="utf-8")
            profile, _, study_sha = resolve_profile("four_gpu_research", p, "1"*64, "research")
            self.assertEqual(profile["world_size"], 4)
            self.assertEqual(study_sha, sha(p.read_bytes()))
            # This is synthetic gate data for testing only, not permission to alter the real study decision.

    def test_identical_live_streams_cannot_be_overridden_by_a_flag(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name in ["train-retain.u16", "train-dedup.u16"]:
                (root/name).write_bytes(b"\x00\x01\x41\x00\x01\x01")
            with self.assertRaisesRegex(ValueError, "actual training streams are identical"):
                verify_distinct_training_streams(root)
            (root/"train-retain.u16").write_bytes(b"\x00\x01\x41\x00\x01\x01"*2)
            verify_distinct_training_streams(root)


if __name__ == "__main__":
    unittest.main()
