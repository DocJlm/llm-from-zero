"""CPU numerical and input-contract checks; no network, GPU, or external data."""

import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.data import DataLoader

import batches_loss_optimization as lab


class BatchChecks(unittest.TestCase):
    def test_three_plus_one_shapes_and_correspondence(self):
        batches = list(DataLoader(lab.PracticeDataset(), batch_size=3, num_workers=0))
        self.assertEqual([list(b["x"].shape) for b in batches], [[3, 1], [1, 1]])
        self.assertEqual([i for batch in batches for i in batch["id"]], ["t1", "t2", "t3", "t4"])
        for batch in batches:
            for ident, x, y in zip(batch["id"], batch["x"], batch["y"]):
                source = next(row for row in lab.ROWS if row[0] == ident)
                self.assertEqual((x.item(), y.item()), source[1:])

    def test_custom_collate_matches_default(self):
        raw = [{"id": i, "questions": x, "minutes": y} for i, x, y in lab.ROWS]
        custom = list(DataLoader(raw, batch_size=3, collate_fn=lab.collate_records, num_workers=0))
        default = list(DataLoader(lab.PracticeDataset(), batch_size=3, num_workers=0))
        for a, b in zip(custom, default):
            self.assertEqual(a["id"], b["id"])
            torch.testing.assert_close(a["x"], b["x"])
            torch.testing.assert_close(a["y"], b["y"])
        with self.assertRaises(ValueError):
            lab.collate_records([])

    def test_shuffle_repeatable_and_covers_once_each_epoch(self):
        a, b = lab.batch_observations(), lab.batch_observations()
        self.assertEqual(a["shuffled_epochs"], b["shuffled_epochs"])
        for epoch in a["shuffled_epochs"]:
            self.assertEqual(sorted(i for batch in epoch for i in batch), ["t1", "t2", "t3", "t4"])

    def test_drop_last_and_evaluation_denominators(self):
        r = lab.batch_observations()
        self.assertEqual(r["drop_last_ids"], [["t1", "t2", "t3"]])
        self.assertEqual(r["weighted_mean"], .75)
        self.assertAlmostEqual(r["wrong_mean_of_batch_means"], 5/6)
        self.assertEqual(len(DataLoader(lab.PracticeDataset(), batch_size=5, drop_last=True)), 0)


class LossChecks(unittest.TestCase):
    def setUp(self):
        self.z = torch.tensor([[math.log(2), 0., 0.], [0., math.log(2), 0.]], dtype=lab.DTYPE)
        self.y = torch.tensor([0, 2], dtype=torch.int64)

    def test_index_ce_manual_value_and_gradient(self):
        z = self.z.clone().requires_grad_()
        value = lab.checked_ce(z, self.y)
        value.backward()
        self.assertAlmostEqual(value.item(), 1.5*math.log(2))
        torch.testing.assert_close(z.grad, torch.tensor([[-.25, .125, .125], [.125, .25, -.375]], dtype=lab.DTYPE))

    def test_index_and_onehot_unweighted_agree(self):
        onehot = F.one_hot(self.y, num_classes=3).to(lab.DTYPE)
        torch.testing.assert_close(lab.checked_ce(self.z, self.y), lab.checked_ce(self.z, onehot))

    def test_soft_ce_hand_formula_and_gradient(self):
        y = torch.tensor([[.5, .25, .25], [.1, .7, .2]], dtype=lab.DTYPE)
        z = self.z.clone().requires_grad_()
        loss = lab.checked_ce(z, y)
        loss.backward()
        self.assertAlmostEqual(loss.item(), 1.4*math.log(2))
        torch.testing.assert_close(z.grad, (z.detach().softmax(dim=1) - y) / 2)

    def test_soft_validation_rejects_invalid_probabilities(self):
        # Native CE accepts this tensor without enforcing probability row sums.
        native = F.cross_entropy(self.z, torch.ones(2, 3, dtype=lab.DTYPE))
        self.assertTrue(torch.isfinite(native).item())
        for target in [torch.ones(2, 3, dtype=lab.DTYPE), torch.zeros(2, 3, dtype=lab.DTYPE),
                       torch.tensor([[1.1, -.1, 0.], [1., 0., 0.]], dtype=lab.DTYPE),
                       torch.full((2, 3), math.nan, dtype=lab.DTYPE)]:
            with self.assertRaises(ValueError):
                lab.checked_ce(self.z, target)
        with self.assertRaises(ValueError):
            lab.checked_ce(self.z, torch.full((2, 3), 1/3, dtype=lab.DTYPE), ignore_index=-1)

    def test_index_shape_dtype_range_and_empty(self):
        for target in [torch.tensor([0., 2.]), torch.tensor([[0], [2]]),
                       torch.tensor([0, 3]), torch.tensor([0, -1]), torch.tensor([False, True])]:
            with self.assertRaises(ValueError):
                lab.checked_ce(self.z, target)
        for z in [self.z[:0], self.z[:, :1], self.z.to(torch.int64), torch.full_like(self.z, math.inf)]:
            with self.assertRaises(ValueError):
                lab.checked_ce(z, self.y)

    def test_ce_class_weights_use_target_weight_sum(self):
        weights = torch.tensor([1., 2., 3.], dtype=lab.DTYPE)
        numerator = lab.checked_ce(self.z, self.y, weight=weights, reduction="sum")
        denominator = weights[self.y].sum()
        mean = lab.checked_ce(self.z, self.y, weight=weights)
        self.assertAlmostEqual(numerator.item(), 7*math.log(2))
        self.assertEqual(denominator.item(), 4.)
        self.assertAlmostEqual(mean.item(), 7*math.log(2)/4)
        onehot = F.one_hot(self.y, 3).to(lab.DTYPE)
        self.assertAlmostEqual(lab.checked_ce(self.z, onehot, weight=weights).item(), numerator.item()/2)
        for weight in [torch.zeros(3, dtype=lab.DTYPE), torch.tensor([1., -1., 1.], dtype=lab.DTYPE)]:
            with self.assertRaises(ValueError):
                lab.checked_ce(self.z, self.y, weight=weight)

    def test_ignored_row_zero_gradient_and_all_ignored_rejected(self):
        z = torch.cat([self.z, torch.tensor([[1., 2., 3.]], dtype=lab.DTYPE)]).requires_grad_()
        y = torch.tensor([0, 2, -100], dtype=torch.int64)
        value = lab.checked_ce(z, y)
        value.backward()
        self.assertAlmostEqual(value.item(), 1.5*math.log(2))
        self.assertEqual(z.grad[-1].tolist(), [0., 0., 0.])
        self.assertEqual(lab.checked_ce(z.detach(), y, reduction="none")[-1].item(), 0.)
        with self.assertRaises(ValueError):
            lab.checked_ce(z.detach(), torch.full((3,), -100, dtype=torch.int64))

    def test_token_class_axis_flatten_matches_transpose(self):
        data = lab.loss_observations()["token_layout"]
        z = torch.tensor(data["logits"], dtype=lab.DTYPE)
        y = torch.tensor(data["targets"], dtype=torch.int64)
        flattened = lab.checked_ce(z.reshape(-1, 3), y.reshape(-1))
        transposed = F.cross_entropy(z.transpose(1, 2), y, ignore_index=-100)
        torch.testing.assert_close(flattened, transposed)
        self.assertAlmostEqual(flattened.item(), 4*math.log(2)/3)
        self.assertNotAlmostEqual(flattened.item(), data["mean_of_sequence_means"])

    def test_passing_softmax_is_a_different_objective(self):
        original = lab.checked_ce(self.z, self.y)
        changed = lab.checked_ce(self.z.softmax(dim=1), self.y)
        self.assertGreater(abs(original.item() - changed.item()), .01)

    def test_bce_extreme_values_and_analytic_gradient(self):
        z = torch.tensor([1000., -1000., 0., math.log(3)], dtype=lab.DTYPE, requires_grad=True)
        y = torch.tensor([0., 1., 1., 1.], dtype=lab.DTYPE)
        value = lab.checked_masked_bce(z, y)
        value.backward()
        self.assertTrue(torch.isfinite(value).item())
        self.assertAlmostEqual(value.item(), (2000 + math.log(2) + math.log(4/3))/4)
        torch.testing.assert_close(z.grad, torch.tensor([.25, -.25, -.125, -.0625], dtype=lab.DTYPE))

    def test_bce_mask_selection_and_zero_gradient(self):
        z = torch.zeros(2, 2, dtype=lab.DTYPE, requires_grad=True)
        y = torch.tensor([[1., 0.], [0., 1.]], dtype=lab.DTYPE)
        mask = torch.tensor([[True, False], [True, True]])
        value = lab.checked_masked_bce(z, y, mask)
        value.backward()
        self.assertAlmostEqual(value.item(), math.log(2))
        torch.testing.assert_close(z.grad, torch.tensor([[-1/6, 0.], [1/6, -1/6]], dtype=lab.DTYPE))
        z2 = torch.tensor([0., math.nan], dtype=lab.DTYPE, requires_grad=True)
        y2 = torch.tensor([1., math.nan], dtype=lab.DTYPE)
        selected = lab.checked_masked_bce(z2, y2, torch.tensor([True, False]))
        selected.backward()
        self.assertAlmostEqual(selected.item(), math.log(2))
        self.assertEqual(z2.grad.tolist(), [-.5, 0.])

    def test_bce_input_contracts(self):
        z = torch.zeros(2, dtype=lab.DTYPE)
        for target in [torch.zeros(2, 1, dtype=lab.DTYPE), torch.tensor([0, 1]),
                       torch.tensor([0., 2.], dtype=lab.DTYPE), torch.tensor([0., math.nan], dtype=lab.DTYPE)]:
            with self.assertRaises(ValueError):
                lab.checked_masked_bce(z, target)
        for mask in [torch.zeros(2, dtype=torch.bool), torch.ones(2), torch.ones(2, 1, dtype=torch.bool)]:
            with self.assertRaises(ValueError):
                lab.checked_masked_bce(z, torch.zeros_like(z), mask)

    def test_nonzero_ce_numeric_gradient(self):
        z = self.z.clone().requires_grad_()
        lab.checked_ce(z, self.y).backward()
        h = 1e-5
        for row in range(2):
            for col in range(3):
                plus, minus = self.z.clone(), self.z.clone()
                plus[row, col] += h
                minus[row, col] -= h
                numeric = (lab.checked_ce(plus, self.y) - lab.checked_ce(minus, self.y)) / (2*h)
                self.assertAlmostEqual(numeric.item(), z.grad[row, col].item(), places=9)


def independent_probe(name, gradients, decay=0.):
    theta = 1.
    velocity = first = second = 0.
    result = []
    for step, supplied in enumerate(gradients, start=1):
        gradient = supplied + decay*theta if name != "adamw" else supplied
        if name == "sgd":
            update = gradient
        elif name == "momentum":
            velocity = .9*velocity + gradient
            update = velocity
        else:
            first = .9*first + .1*gradient
            second = .99*second + .01*gradient*gradient
            corrected_first = first/(1-.9**step)
            corrected_second = second/(1-.99**step)
            update = corrected_first/(math.sqrt(corrected_second)+1e-8)
        if name == "adamw":
            theta *= 1-.1*decay
        theta -= .1*update
        result.append(theta)
    return result


class OptimizationChecks(unittest.TestCase):
    def test_all_optimizer_probes_match_scalar_rules(self):
        for name in ["sgd", "momentum", "adam", "adamw"]:
            rows = lab.optimizer_probe(name)["history"]
            for row, expected in zip(rows, independent_probe(name, [2., -1., 3.])):
                self.assertAlmostEqual(row["after"], expected, places=13)

    def test_momentum_state_and_adam_bias_correction(self):
        momentum = lab.optimizer_probe("momentum")["history"]
        self.assertEqual([row["state"]["momentum_buffer"] for row in momentum], [2., .8, 3.72])
        adam = lab.optimizer_probe("adam")["history"][0]
        self.assertAlmostEqual(adam["state"]["exp_avg"], .2)
        self.assertAlmostEqual(adam["state"]["exp_avg_sq"], .04)
        self.assertAlmostEqual(adam["after"], 1-.1*2/(2+1e-8))

    def test_decoupled_decay_differs_from_l2_in_adam(self):
        a = lab.optimizer_probe("adam", gradients=(0.,), decay=.1)["history"][0]
        w = lab.optimizer_probe("adamw", gradients=(0.,), decay=.1)["history"][0]
        self.assertAlmostEqual(a["after"], .90000001, places=9)
        self.assertAlmostEqual(w["after"], .99)
        self.assertGreater(a["state"]["exp_avg_sq"], 0)
        self.assertEqual(w["state"]["exp_avg_sq"], 0)

    def test_adam_explicit_decoupled_option_matches_adamw(self):
        p = nn.Parameter(torch.tensor(1., dtype=lab.DTYPE))
        optimizer = torch.optim.Adam([p], lr=.1, betas=(.9, .99), weight_decay=.1,
                                     decoupled_weight_decay=True, foreach=False, fused=False)
        p.grad = torch.tensor(0., dtype=lab.DTYPE)
        optimizer.step()
        self.assertAlmostEqual(p.item(), .99)

    def test_adamw_none_gradient_skips_decay_but_zero_tensor_does_not(self):
        p = nn.Parameter(torch.tensor(1., dtype=lab.DTYPE))
        optimizer = torch.optim.AdamW([p], lr=.1, weight_decay=.1, foreach=False, fused=False)
        optimizer.step()
        self.assertEqual(p.item(), 1.)
        p.grad = torch.tensor(0., dtype=lab.DTYPE)
        optimizer.step()
        self.assertAlmostEqual(p.item(), .99)

    def test_unequal_microbatches_equal_full_gradient(self):
        full, weighted = lab.accumulation_probe("large"), lab.accumulation_probe("weighted")
        for key in ["weight", "bias", "loss", "last_or_accumulated_gradient"]:
            self.assertEqual(full[key], weighted[key])
        self.assertEqual(weighted["last_or_accumulated_gradient"], [-50., -13.5])
        wrong = lab.accumulation_probe("wrong_equal")
        self.assertAlmostEqual(wrong["last_or_accumulated_gradient"][0], -70.)
        self.assertAlmostEqual(wrong["last_or_accumulated_gradient"][1], -49/3)

    def test_separate_steps_are_not_accumulation(self):
        separate = lab.accumulation_probe("separate_updates")
        self.assertEqual(separate["optimizer_steps"], 2)
        self.assertAlmostEqual(separate["weight"], 2.9833333333333334)
        self.assertAlmostEqual(separate["bias"], .83)
        self.assertNotAlmostEqual(separate["weight"], lab.accumulation_probe("weighted")["weight"])

    def test_scheduler_records_used_and_next_rate(self):
        rows = lab.schedule_probe()["history"]
        self.assertEqual([row["lr_used"] for row in rows], [.1, .1, .05, .05, .025])
        self.assertEqual([row["lr_next"] for row in rows], [.1, .05, .05, .025, .025])
        for row in rows:
            self.assertAlmostEqual(row["after"], row["before"]-row["lr_used"])


class OutputChecks(unittest.TestCase):
    def test_new_directory_only_and_report_roundtrip(self):
        r = lab.report()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)/"new"
            lab.save(r, target)
            self.assertEqual(json.loads((target/"report.json").read_text(encoding="utf-8")), r)
            before = (target/"report.json").read_bytes()
            with self.assertRaises(FileExistsError):
                lab.save(r, target)
            self.assertEqual(before, (target/"report.json").read_bytes())

    def test_default_cli_does_not_write_files(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, "-X", "utf8", str(Path(lab.__file__).resolve())],
                                    cwd=directory, capture_output=True, text=True, encoding="utf-8",
                                    check=True, timeout=45)
            parsed = json.loads(result.stdout)
            self.assertEqual(parsed["batches"]["weighted_mean"], .75)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    torch.set_num_threads(1)
    unittest.main(verbosity=2)
