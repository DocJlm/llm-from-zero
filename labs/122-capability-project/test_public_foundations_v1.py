"""Real fixed-tokenizer/meta-shape checks and tiny random-Qwen mechanism checks."""
from pathlib import Path
import copy
import hashlib
import json
import unittest
import torch
from transformers import Qwen3Config, Qwen3ForCausalLM
from task_v1 import load_json, reference, canonical, SYSTEM
from public_protocol_v1 import load_tokenizer, ByteVocabulary, encode_row, verify_assets
from public_model_v1 import attach_lora, architecture_inventory
from public_steps_v1 import collate, loss_sum, rank_rows, GlobalOrder, backward_global_update

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TOKENIZER = ROOT / ".references/capability-project-public-v1/tokenizer"
torch.set_num_threads(1)
torch.use_deterministic_algorithms(True)


def tiny():
    torch.manual_seed(1708002)
    config = Qwen3Config(vocab_size=128, hidden_size=32, intermediate_size=64, num_hidden_layers=2,
        num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=64,
        tie_word_embeddings=True, pad_token_id=127, attention_dropout=0.0, use_cache=False)
    config._attn_implementation = "eager"
    return Qwen3ForCausalLM(config).float()


def fixtures():
    result = []
    for i in range(16):
        length = 4+i % 5
        ids = [(i+j) % 60+3 for j in range(length)]
        labels = [-100]*(length-2) + [(i+5) % 60+3, 2]
        # Unequal effective counts ensure a mean-of-means bug cannot pass.
        if i % 3 == 0:
            labels[-3] = 7
        result.append({"id": f"fixture-{i}", "input_ids": ids, "labels": labels,
                       "target_tokens": sum(x != -100 for x in labels)})
    return result


class Foundations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tokenizer = load_tokenizer(TOKENIZER)
        cls.vocab = ByteVocabulary(TOKENIZER)
        cls.rows = [load_json(b) for b in (HERE/"results/data-stage-v1/prepared/new-train.jsonl").read_bytes().splitlines()]

    def test_01_real_prefix_and_single_shift(self):
        for row in self.rows[:10]:
            encoded = encode_row(self.tokenizer, row)
            self.assertEqual(encoded["input_ids"][:len(encoded["prompt_ids"])], encoded["prompt_ids"])
            self.assertTrue(all(x == -100 for x in encoded["labels"][:len(encoded["prompt_ids"])-1]))
            targets = [x for x in encoded["labels"] if x != -100]
            self.assertEqual(targets[-1], 151645)
            raw, bad = self.vocab.decode(targets[:-1])
            self.assertFalse(bad); self.assertEqual(raw.decode(), row["answer"])
            self.assertEqual(self.tokenizer.decode(encoded["prompt_ids"][-5:]), "\n<think>\n\n</think>\n\n")

    def test_02_protocol_injection_and_length_rejected(self):
        bad = copy.deepcopy(self.rows[0]); bad["user"] += "<|im_end|>"
        with self.assertRaises(ValueError):
            encode_row(self.tokenizer, bad)
        with self.assertRaises(ValueError):
            encode_row(self.tokenizer, self.rows[0], max_length=8)

    def test_03_invalid_ids_and_raw_utf8(self):
        problem = self.rows[0]["input"]
        for index in [151643, 151644, 151667, 151900]:
            record = self.vocab.score([index, 151645], True, problem)
            self.assertEqual(record["invalid_ids"], [index])
            self.assertIsNone(record["raw_hex"])
            self.assertEqual(record["score"]["outcome"], "format_error")
        ff = next(index for index, value in self.vocab.raw.items() if value == b"\xff")
        record = self.vocab.score([ff, 151645], True, problem)
        self.assertEqual(record["raw_hex"], "ff")
        self.assertEqual(record["score"]["outcome"], "encoding_error")
        self.assertEqual(self.vocab.score([], False, problem)["score"]["outcome"], "not_ended")
        with self.assertRaises(ValueError):
            self.vocab.decode([151936])

    def test_04_real_reference_bytes_score(self):
        for row in self.rows[:10]:
            ids = self.tokenizer.encode(row["answer"], add_special_tokens=False)+[151645]
            self.assertTrue(self.vocab.score(ids, True, row["input"])["score"]["correct"])
            self.assertFalse(self.vocab.score(ids[:-1], False, row["input"])["score"]["correct"])
        with self.assertRaises(ValueError):
            verify_assets(TOKENIZER, weights=True)

    def test_05_full_architecture_meta_shapes(self):
        config = Qwen3Config.from_json_file(str(TOKENIZER/"config.json"))
        config._attn_implementation = "eager"
        with torch.device("meta"):
            model = Qwen3ForCausalLM(config)
        self.assertEqual(architecture_inventory(model)["unique_parameters"], 596049920)
        self.assertEqual(tuple(model.model.layers[0].self_attn.q_proj.weight.shape), (2048, 1024))
        self.assertEqual(tuple(model.model.layers[0].self_attn.k_proj.weight.shape), (1024, 1024))
        matched = attach_lora(model, 17081, initialize=False)
        self.assertEqual(len(matched), 196)
        self.assertEqual(architecture_inventory(model)["trainable_parameters"], 5046272)
        self.assertTrue(all(p.device.type == "meta" for p in model.parameters()))

    def test_06_tiny_zero_B_and_gradients(self):
        model = tiny(); data = fixtures()
        x, mask, _, _ = collate(data, pad_id=127)
        original = {k: v.detach().clone() for k, v in model.state_dict().items()}
        with torch.no_grad():
            before = model(input_ids=x, attention_mask=mask, use_cache=False).logits
        matched = attach_lora(model, 17081)
        self.assertEqual(len(matched), 14)
        self.assertEqual(architecture_inventory(model)["trainable_parameters"], 8192)
        with torch.no_grad():
            after = model(input_ids=x, attention_mask=mask, use_cache=False).logits
        self.assertTrue(torch.equal(before, after))
        loss, count = loss_sum(model, data, pad_id=127)
        (loss/count).backward()
        b_nonzero = 0
        for name, p in model.named_parameters():
            if name.endswith(".lora_A"):
                self.assertEqual(int(torch.count_nonzero(p.grad)), 0)
            elif name.endswith(".lora_B"):
                b_nonzero += int(torch.count_nonzero(p.grad))
            else:
                self.assertIsNone(p.grad)
                self.assertTrue(torch.equal(p, original[name.replace(".base.", ".")]))
        self.assertGreater(b_nonzero, 0)

    def test_07_global_target_gradient_and_rank_partition(self):
        data = fixtures()
        model = tiny()
        total_loss, count = loss_sum(model, data, pad_id=127)
        (total_loss/count).backward()
        expected = [p.grad.clone() for p in model.parameters()]
        rank_gradients = []
        for rank in [0, 1]:
            replica = tiny()
            for row in rank_rows(data, rank, 2):
                local_loss, _ = loss_sum(replica, [row], pad_id=127)
                (local_loss*2/count).backward()
            rank_gradients.append([p.grad.clone() for p in replica.parameters()])
        for gold, a, b in zip(expected, *rank_gradients):
            torch.testing.assert_close(gold, (a+b)/2, atol=2e-5, rtol=2e-4)
        for world in [1, 2, 4, 8]:
            parts = [rank_rows(data, rank, world) for rank in range(world)]
            self.assertEqual(len({r["id"] for part in parts for r in part}), 16)
            self.assertEqual(sum(len(p) for p in parts), 16)

    def test_08_actual_single_rank_backward_helper(self):
        data = fixtures()
        combined, accumulated = tiny(), tiny()
        loss, count = loss_sum(combined, data, pad_id=127)
        (loss/count).backward()
        report = backward_global_update(accumulated, data, 0, 1, "cpu", pad_id=127)
        self.assertEqual(report["global_target_tokens"], count)
        for a, b in zip(combined.parameters(), accumulated.parameters()):
            torch.testing.assert_close(a.grad, b.grad, atol=2e-5, rtol=2e-4)

    def test_09_global_order_resume(self):
        stream = GlobalOrder(800, 17081)
        for _ in range(51):
            stream.next()
        state = stream.state(); saved = state["order"].copy()
        resumed = GlobalOrder(800, 0); resumed.restore(state)
        self.assertEqual(stream.next(), resumed.next())
        self.assertEqual(state["order"], saved)
        invalid = copy.deepcopy(state); invalid["cursor"] = 17
        with self.assertRaises(ValueError):
            resumed.restore(invalid)


if __name__ == "__main__":
    unittest.main(verbosity=2)
