import math
import unittest

import torch
from transformers import GPTNeoXConfig, GPTNeoXForCausalLM

from observe import aggregate, shifted_nll


class ScoringTests(unittest.TestCase):
    def test_shift_matches_next_token_not_current_token(self):
        # True next-token probabilities are 0.5 and 0.6; the last logit is unused.
        ids = torch.tensor([[0, 1, 2]])
        probabilities = torch.tensor([[[0.2, 0.5, 0.3], [0.1, 0.3, 0.6], [0.8, 0.1, 0.1]]])
        total, count = shifted_nll(probabilities.log(), ids)
        self.assertEqual(count, 2)
        self.assertAlmostEqual(total, -math.log(0.5) - math.log(0.6), places=6)

    def test_uniform_and_token_weighted_aggregation(self):
        total, count = shifted_nll(torch.zeros(1, 4, 3), torch.tensor([[0, 1, 2, 0]]))
        self.assertAlmostEqual(total / count, math.log(3), places=6)
        result = aggregate([{"nll_sum": 2.0, "scored_tokens": 1}, {"nll_sum": 4.0, "scored_tokens": 4}])
        self.assertAlmostEqual(result["mean_nll"], 1.2)
        self.assertEqual(result["scored_tokens"], 5)

    def test_causal_mask_and_library_loss_agree_with_manual_shift(self):
        torch.manual_seed(7)
        model = GPTNeoXForCausalLM(GPTNeoXConfig(
            vocab_size=13, hidden_size=16, intermediate_size=32,
            num_hidden_layers=1, num_attention_heads=2,
            max_position_embeddings=16, attention_dropout=0.0,
            hidden_dropout=0.0, attn_implementation="eager",
        )).eval()
        ids = torch.tensor([[1, 2, 3, 4]])
        with torch.inference_mode():
            original = model(ids, labels=ids)
            changed = model(torch.tensor([[1, 2, 9, 10]]))
        torch.testing.assert_close(original.logits[:, :2], changed.logits[:, :2])
        total, count = shifted_nll(original.logits, ids)
        self.assertAlmostEqual(total / count, original.loss.item(), places=6)


if __name__ == "__main__":
    unittest.main()
