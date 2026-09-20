"""Targeted new SFT protocol checks; no old full suite or heldout evaluation."""
import argparse
import copy
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import torch
from torch.nn import functional as F

import protocol as p
import train as lab
import reports

RESULTS = {}


def fixture(vocabulary, contents=("一", "二", "三", "零")):
    return p.compile_example({"id": "independent-fixture", "split": "train", "knowledge_group": "fixture",
                              "messages": [{"role": "user" if i % 2 == 0 else "assistant", "content": text}
                                           for i, text in enumerate(contents)]}, vocabulary)


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trainer = lab.Trainer("assistant_only")
        cls.vocab = cls.trainer.vocabulary

    def test_01_fixed_data_and_target_counts(self):
        self.assertEqual(len(self.vocab), 325)
        for split, n, full, answer in [("train", 24, 526, 165), ("validation", 8, 182, 62), ("test", 8, 160, 45)]:
            rows = self.trainer.samples[split]
            self.assertEqual(len(rows), n)
            self.assertEqual(p.target_counts(rows)["full_sequence_targets"], full)
            self.assertEqual(p.target_counts(rows)["assistant_only_targets"], answer)
            self.assertTrue(all(len(r["inputs"]) <= 32 for r in rows))
        self.assertEqual(sum(len(r["answers"]) for r in self.trainer.samples["train"]), 36)

    def test_02_train_only_and_group_boundary(self):
        data = copy.deepcopy(self.trainer.data)
        validation = next(r for r in data["examples"] if r["split"] == "validation")
        validation["messages"][0]["content"] += "龘"
        old_vocab = self.trainer.base["vocabulary"]
        self.assertEqual(p.build_vocabulary(data, old_vocab), self.vocab)
        rows = p.make_samples(data, self.vocab)
        self.assertTrue(any(u["character"] == "龘" for r in rows["validation"] for u in r["unknowns"]))
        data["examples"][0]["split"] = "test"
        with self.assertRaises(ValueError):
            p.validate_data(data)

    def test_03_original_two_turn_table(self):
        row = fixture(self.vocab)
        a, b, c, d = [self.vocab.index(x) for x in ("一", "二", "三", "零")]
        expected = [p.BOS, p.USER, a, p.EOT, p.ASSISTANT, b, p.EOT, p.USER, c, p.EOT, p.ASSISTANT, d, p.EOT]
        self.assertEqual(row["full_ids"], expected)
        self.assertEqual(row["inputs"], expected[:-1])
        self.assertEqual(row["full_sequence"], expected[1:])
        labels = [p.IGNORE] * 12
        for index, value in [(4, b), (5, p.EOT), (10, d), (11, p.EOT)]:
            labels[index] = value
        self.assertEqual(row["assistant_only"], labels)
        self.assertNotEqual(row["assistant_only"][1:], labels)
        single = fixture(self.vocab, ("一", "二"))
        self.assertEqual(sum(t != p.IGNORE for t in single["assistant_only"]), 2)

    def test_04_invalid_conversations(self):
        mutations = [lambda d: d["examples"][0]["messages"][1].update(content=""),
                     lambda d: d["examples"][0]["messages"][0].update(role="assistant"),
                     lambda d: d["examples"][0]["messages"][0].update(content="<eot>"),
                     lambda d: d["examples"][0]["messages"][0].update(content="一\n二"),
                     lambda d: d["examples"][0]["messages"][0].update(content="一" * 34),
                     lambda d: d["examples"][1].update(id=d["examples"][0]["id"])]
        for change in mutations:
            data = copy.deepcopy(self.trainer.data)
            change(data)
            with self.assertRaises(ValueError):
                p.validate_data(data)
        row = fixture(self.vocab, ("一", "二"))
        with self.assertRaises(ValueError):
            p.collate([row], "assistant_only", padding="left")
        row["assistant_only"] = [p.IGNORE] * len(row["inputs"])
        with self.assertRaises(ValueError):
            p.collate([row], "assistant_only")

    def test_05_old_weights_logits_softmax_denominator(self):
        model = self.trainer.model
        original = reports.model_from_weights(self.trainer.base["model_config"], self.trainer.base["model"])
        for name, value in self.trainer.base["model"].items():
            copied = model.state_dict()[name]
            self.assertTrue(torch.equal(value, copied[:283] if name in ("head.weight", "token_embedding.weight") else copied))
        self.assertIsNot(model.head.weight, model.token_embedding.weight)
        self.assertEqual(sum(x.numel() for x in model.parameters()), 47296)
        errors, deltas = [], []
        with torch.no_grad():
            for ids in [[[2, 6, 7, 10]], [[2, 6], [2, 7]]]:
                inputs = torch.tensor(ids, dtype=torch.long)
                before, after = original(inputs), model(inputs)
                self.assertTrue(torch.allclose(before, after[..., :283], rtol=2e-12, atol=2e-12))
                log_old = torch.logsumexp(before, -1)
                log_all = torch.logsumexp(after, -1)
                gold = torch.full(inputs.shape, 6, dtype=torch.long)
                old_nll = -before.gather(-1, gold.unsqueeze(-1)).squeeze(-1) + log_old
                new_nll = -after.gather(-1, gold.unsqueeze(-1)).squeeze(-1) + log_all
                self.assertTrue(torch.allclose(new_nll - old_nll, log_all - log_old, rtol=2e-12, atol=2e-12))
                self.assertTrue(torch.all(new_nll > old_nll))
                errors.append(float((before - after[..., :283]).abs().max()))
                deltas.extend((new_nll - old_nll).flatten().tolist())
        RESULTS["old_logits_max_difference"] = max(errors)
        RESULTS["expanded_denominator_nll_increases"] = deltas

    def test_06_direct_logit_gradient_and_mean(self):
        generator = torch.Generator().manual_seed(5476)
        logits = torch.randn(2, 4, 7, generator=generator, dtype=torch.float64, requires_grad=True)
        targets = torch.tensor([[2, -100, 6, -100], [1, 0, 5, -100]])
        loss = lab.decoder.language_loss(logits, targets)
        loss.backward()
        expected = logits.detach().softmax(-1)
        valid = targets != -100
        for b, t in valid.nonzero().tolist():
            expected[b, t, targets[b, t]] -= 1
        expected *= valid.to(logits.dtype)[..., None] / int(valid.sum())
        self.assertTrue(torch.allclose(logits.grad, expected, atol=2e-15, rtol=2e-15))
        self.assertTrue(torch.equal(logits.grad[~valid], torch.zeros_like(logits.grad[~valid])))
        RESULTS["direct_logit_gradient_max_difference"] = float((logits.grad - expected).abs().max())
        self.assertEqual((2 * 1 + 8 * 3) / 10, 2.6)
        # Pure label fixture with PAD and EOT sharing ID5, only actual positions score.
        ids, attended, mask = [2, 3, 6, 5, 4, 7, 5, 5, 5], [1] * 7 + [0] * 2, [0, 0, 0, 0, 0, 1, 1, 0, 0]
        self.assertEqual([token if a and m else -100 for token, a, m in zip(ids, attended, mask)], [-100] * 5 + [7, 5, -100, -100])

    def test_07_right_padding_and_prompt_gradient(self):
        model = self.trainer.model
        model.zero_grad(set_to_none=True)
        long = fixture(self.vocab)
        short = fixture(self.vocab, ("一", "二"))
        inputs, targets = p.collate([long, short], "assistant_only")
        logits = model(inputs)
        logits.retain_grad()
        loss = lab.decoder.language_loss(logits, targets)
        loss.backward()
        valid = targets != p.IGNORE
        self.assertTrue(torch.equal(logits.grad[~valid], torch.zeros_like(logits.grad[~valid])))
        self.assertEqual(float(model.token_embedding.weight.grad[p.PAD].abs().sum()), 0)
        self.assertGreater(float(model.head.weight.grad[p.PAD].abs().sum()), 0)
        with torch.no_grad():
            direct = model(torch.tensor([short["inputs"]]))
            self.assertTrue(torch.allclose(direct[0], logits[1, :len(short["inputs"])], atol=2e-12, rtol=2e-12))
        hidden = model.embed(inputs).detach().requires_grad_()
        hidden_loss = lab.decoder.language_loss(model.forward_hidden(hidden), targets)
        gradient, = torch.autograd.grad(hidden_loss, hidden)
        self.assertEqual(float(gradient[1, len(short["inputs"]):].abs().sum()), 0)
        self.assertGreater(float(gradient[0, 2].abs().sum()), 0)
        RESULTS["ignored_logit_positions_zero"] = True
        RESULTS["right_PAD_input_embedding_row_grad_norm"] = float(model.token_embedding.weight.grad[p.PAD].norm())
        RESULTS["output_head_PAD_class_row_grad_norm_nonzero"] = float(model.head.weight.grad[p.PAD].norm())
        RESULTS["user_input_hidden_gradient_norm"] = float(gradient[0, 2].norm())
        model.zero_grad(set_to_none=True)

    def test_08_causality_and_two_direction_derivatives(self):
        model = self.trainer.model
        row = fixture(self.vocab)
        inputs, targets = p.collate([row], "assistant_only")
        changed = inputs.clone()
        changed[0, 11] = self.vocab.index("一")
        with torch.no_grad():
            before, after = model(inputs), model(changed)
            self.assertTrue(torch.equal(before[:, :11], after[:, :11]))
        errors = []
        for parameter, index in [(model.token_embedding.weight, p.USER), (model.head.weight, p.EOT)]:
            direction = torch.zeros_like(parameter)
            direction[index, :3] = torch.tensor([1.0, -.5, .25], dtype=torch.float64)
            derivative, = torch.autograd.grad(lab.decoder.language_loss(model(inputs), targets), parameter)
            analytic = float((derivative * direction).sum())
            original = parameter.detach().clone()
            epsilon = 1e-5
            values = []
            with torch.no_grad():
                for sign in (1, -1):
                    parameter.copy_(original + sign * epsilon * direction)
                    values.append(float(lab.decoder.language_loss(model(inputs), targets)))
                parameter.copy_(original)
            finite_difference = (values[0] - values[1]) / (2 * epsilon)
            self.assertTrue(math.isclose(analytic, finite_difference, rel_tol=2e-5, abs_tol=2e-7))
            errors.append({"row": index, "analytic": analytic, "finite_difference": finite_difference,
                           "absolute_error": abs(analytic - finite_difference)})
        RESULTS["two_new_row_directional_derivatives"] = errors

    def test_09_same_initial_batch_real_updates(self):
        full, assistant = lab.Trainer("full_sequence"), lab.Trainer("assistant_only")
        self.assertTrue(lab.old.equal_state(full.model.state_dict(), assistant.model.state_dict()))
        self.assertEqual(len(full.optimizer.state), 0)
        for trainer in (full, assistant):
            trainer.start()
            trainer.train_until(1)
            self.assertFalse(lab.old.equal_state(trainer.initial_model, trainer.model.state_dict()))
            self.assertTrue(all(x.grad is None for x in trainer.model.parameters()))
        self.assertEqual(full.history[0]["sample_indices"], assistant.history[0]["sample_indices"])
        self.assertNotEqual(full.history[0]["scored_targets"], assistant.history[0]["scored_targets"])

    def test_10_checkpoint_restore_rejects_field_changes(self):
        trainer = lab.Trainer("assistant_only")
        trainer.start(); trainer.train_until(2)
        state = trainer.checkpoint()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "state.pt"
            lab.save_pt(path, state)
            loaded = lab.load_pt(path)
            left, right = lab.Trainer.restore(loaded), lab.Trainer.restore(loaded)
            left.train_until(3)
            right.train_until(3)
            self.assertTrue(lab.old.equal_state(left.checkpoint(), right.checkpoint()))
            self.assertTrue(lab.old.equal_state(state, loaded))
        mutations = {
            "missing_optimizer": lambda x: x.pop("optimizer"),
            "missing_sampler": lambda x: x.pop("sampler"),
            "old_schema": lambda x: x.update(schema="lab30-training-v1"),
            "branch": lambda x: x.update(branch="full_sequence"),
            "mask_config": lambda x: x["config"]["objectives"].update(assistant_only="last_turn_only"),
            "context": lambda x: x["model_config"].update(context=33),
            "source": lambda x: x["identity"].update(protocol_sha256="0" * 64),
            "vocabulary": lambda x: x["vocabulary"].__setitem__(4, "wrong"),
            "data": lambda x: x["identity"].update(data_sha256="0" * 64),
            "dtype": lambda x: x["model"].update({"head.weight": x["model"]["head.weight"].float()}),
            "step": lambda x: x.update(step=3),
            "cursor": lambda x: x["sampler"].update(cursor=0),
            "permutation": lambda x: x["sampler"]["order"].__setitem__(0, x["sampler"]["order"][1]),
            "eval_schedule": lambda x: x["evaluations"][0].update(step=1),
            "best_selection": lambda x: x["best"].update(step=2),
            "target_count": lambda x: x["history"][0].update(scored_targets=999),
            "moment_step": lambda x: next(iter(x["optimizer"]["state"].values()))["step"].fill_(99),
            "heldout_flag": lambda x: x.update(new_heldout_evaluated=True),
        }
        for name, change in mutations.items():
            candidate = copy.deepcopy(state)
            change(candidate)
            with self.subTest(name=name), self.assertRaises((ValueError, KeyError, TypeError, RuntimeError)):
                lab.Trainer.restore(candidate)
        RESULTS["checkpoint_mutations_rejected"] = list(mutations)

    def test_11_eval_generation_no_training_side_effect(self):
        trainer = lab.Trainer("assistant_only")
        trainer.start(); trainer.train_until(1)
        before = trainer.checkpoint()
        p.evaluate(trainer.model, trainer.samples["validation"])
        reports.generate(trainer.model, trainer.vocabulary, fixture(self.vocab)["answers"][0]["prompt"])
        self.assertTrue(lab.old.equal_state(before, trainer.checkpoint()))

    def test_12_generation_cap_and_coverage(self):
        class FixedModel(torch.nn.Module):
            def __init__(self, chosen):
                super().__init__(); self.chosen = chosen
            def forward(self, ids):
                logits = torch.zeros(*ids.shape, 325, dtype=torch.float64)
                logits[..., self.chosen] = 10
                return logits
        eot = reports.generate(FixedModel(p.EOT), self.vocab, [2] * 29)
        self.assertEqual(eot["new_token_ids"], [p.EOT])
        self.assertEqual(eot["cap"], 4)
        other = reports.generate(FixedModel(p.PAD), self.vocab, [2] * 29)
        self.assertEqual(other["forward_lengths"], [29, 30, 31, 32])
        self.assertEqual(other["stop_reason"], "context_limit")
        self.assertTrue(other["invalid_protocol_or_UNK_content"])
        self.assertEqual(other["new_token_ids"], [0] * 4)
        for split, known in [("train", 36), ("validation", 7), ("test", 6)]:
            self.assertEqual(reports.coverage(self.trainer.samples[split])["fully_encodable_answers"], known)
        # Mapped equality cannot imply original string equality.
        lookup = {x: i for i, x in enumerate(self.vocab)}
        self.assertEqual(lookup.get("龘", p.UNK), lookup.get("靐", p.UNK))
        self.assertNotEqual("龘", "靐")

    def test_13_partial_gate_and_existing_output(self):
        smoke = lab.HERE / "outputs/smoke-v1"
        if not smoke.exists():
            self.skipTest("run documented2-step mechanical smoke first")
        self.assertFalse(p.read_json(smoke / "report.json")["new_heldout_evaluated"])
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "should-not-exist"
            with self.assertRaises(ValueError):
                reports.finalize(smoke, smoke, destination)
            self.assertFalse(destination.exists())
            result = subprocess.run([sys.executable, "-B", "-X", "utf8", str(lab.HERE / "train.py"), "--branch", "assistant_only", "--until-step", "2", "--output", str(smoke)], cwd=tmp, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 2)
            self.assertIn("already exists", result.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
    report = {"schema": "lab54-targeted-checks-v1", "tests_run": result.testsRun, "failures": len(result.failures),
              "errors": len(result.errors), "skipped": len(result.skipped), "results": RESULTS,
              "checks_source_sha256": p.sha(Path(__file__)), "scope": "new protocol/arithmetic and short mechanical updates only, no new heldout scoring or old full suite"}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        lab.write_json(args.output, report)
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
