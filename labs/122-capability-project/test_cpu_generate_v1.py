"""Synthetic decoder checks; none of these examples is a learned-model result."""
import unittest
import torch
from task_v1 import EOS, PAD, canonical, reference
from cpu_generate_v1 import generate_batch, interpret


def row(user="short"):
    data = {"operation": "COPY", "records": [], "query": [], "copy_value": 3}
    return {"id": user, "parent_id": "probe", "task": "copy", "case": "complete",
            "split": "synthetic", "user": user, "input": data}


class Fixed(torch.nn.Module):
    context = 512
    def __init__(self, ids):
        super().__init__(); self.ids = ids; self.calls = 0
    def forward(self, x):
        token = self.ids[min(self.calls, len(self.ids)-1)]
        self.calls += 1
        result = torch.zeros(*x.shape, 259)
        result[:, :, token] = 10
        return result


class GenerationChecks(unittest.TestCase):
    def test_exact_json_and_end(self):
        r = row()
        ids = [*canonical(reference(r["input"])).encode(), EOS]
        model = Fixed(ids)
        records, _ = generate_batch(model, [r])
        self.assertTrue(records[0]["score"]["correct"])
        self.assertEqual(records[0]["sampled_ids"], ids)
        self.assertTrue(model.training)

    def test_protocol_and_utf8_are_not_filtered(self):
        for ids, outcome, raw in [([256, EOS], "format_error", None), ([PAD, EOS], "format_error", None),
                                  ([255, EOS], "encoding_error", "ff")]:
            records, _ = generate_batch(Fixed(ids), [row()])
            self.assertEqual(records[0]["sampled_ids"], ids)
            self.assertEqual(records[0]["score"]["outcome"], outcome)
            self.assertEqual(records[0]["raw_hex"], raw)

    def test_no_end_and_context_limit(self):
        records, _ = generate_batch(Fixed([65]), [row()])
        self.assertEqual(records[0]["sampled_ids"], [65]*64)
        self.assertEqual(records[0]["score"]["outcome"], "not_ended")
        model = Fixed([65]); model.context = 2
        records, calls = generate_batch(model, [row()])
        self.assertEqual(calls, 0)
        self.assertEqual(records[0]["stop_reason"], "context_limit")
        self.assertEqual(interpret([123, 125], "step_budget", row()["input"])["score"]["outcome"], "not_ended")

    def test_last_real_position_for_variable_prompts(self):
        class Position(torch.nn.Module):
            context = 512
            def forward(self, x):
                result = torch.zeros(*x.shape, 259)
                return result.scatter_(-1, ((x+1) % 259).unsqueeze(-1), 10)
        records, _ = generate_batch(Position(), [row("a"), row("a much longer prompt")], max_new_tokens=1)
        self.assertEqual([r["sampled_ids"] for r in records], [[59], [59]])


if __name__ == "__main__":
    torch.set_num_threads(1)
    unittest.main(verbosity=2)
