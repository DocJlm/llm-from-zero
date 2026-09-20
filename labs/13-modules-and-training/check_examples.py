"""Numerical and behavioral checks; run on CPU without external data."""

import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import torch
from torch import nn

import modules_training as lab


class ModuleChecks(unittest.TestCase):
    def test_linear_nonsquare_layout(self):
        layer = nn.Linear(2, 3, dtype=lab.DTYPE)
        with torch.no_grad():
            layer.weight.copy_(torch.tensor([[1., 2.], [-1., 3.], [2., -1.]], dtype=lab.DTYPE))
            layer.bias.copy_(torch.tensor([.5, -1., 0.], dtype=lab.DTYPE))
        value = layer(torch.tensor([[1., 2.]], dtype=lab.DTYPE))
        self.assertEqual(value.detach().tolist(), [[5.5, 4., 0.]])
        self.assertEqual(tuple(layer.weight.shape), (3, 2))

    def test_linear_changes_only_last_dimension(self):
        self.assertEqual(nn.Linear(3, 4)(torch.zeros(2, 5, 3)).shape, (2, 5, 4))
        with self.assertRaises(RuntimeError):
            nn.Linear(3, 4)(torch.zeros(2, 5, 2))

    def test_hand_model_matches_original_formula(self):
        model = lab.HandXOR()
        x = torch.tensor(lab.POINTS + [[.2, .8], [3., 0.]], dtype=lab.DTYPE)
        expected = 2 * (x[:, 0] - x[:, 1]).abs() - 1
        torch.testing.assert_close(model(x).squeeze(1), expected)
        self.assertEqual(lab.module_observations()["predictions"], lab.TARGETS)

    def test_parameter_counts_and_frozen_identity(self):
        model = lab.HandXOR()
        self.assertEqual(sum(p.numel() for p in model.parameters()), 9)
        model.output.bias.requires_grad_(False)
        self.assertEqual(sum(p.numel() for p in model.parameters()), 9)
        self.assertEqual(sum(p.numel() for p in model.parameters() if p.requires_grad), 8)
        self.assertEqual(set(dict(model.named_parameters())),
                         {"hidden.weight", "hidden.bias", "output.weight", "output.bias"})

    def test_ordinary_grad_does_not_register_or_get_updated(self):
        model = nn.Module()
        model.p = nn.Parameter(torch.tensor(2., dtype=lab.DTYPE))
        model.ordinary = torch.tensor(3., dtype=lab.DTYPE, requires_grad=True)
        (4 * model.p + model.ordinary).backward()
        self.assertEqual(model.p.grad.item(), 4.)
        self.assertEqual(model.ordinary.grad.item(), 1.)
        optimizer = torch.optim.SGD(model.parameters(), lr=.1)
        optimizer.step()
        self.assertAlmostEqual(model.p.item(), 1.6)
        self.assertEqual(model.ordinary.item(), 3.)
        self.assertEqual(list(dict(model.named_parameters())), ["p"])

    def test_buffer_vs_ordinary_dtype_and_state(self):
        model = lab.CenteredScore()
        self.assertEqual(model(torch.tensor([2., 4.], dtype=lab.DTYPE)).detach().tolist(), [-1., 3.])
        self.assertEqual(set(model.state_dict()), {"weight", "bias", "center"})
        self.assertEqual(list(dict(model.named_buffers())), ["center"])
        model.float()
        self.assertEqual(model.weight.dtype, torch.float32)
        self.assertEqual(model.center.dtype, torch.float32)
        self.assertEqual(model.scratch.dtype, torch.float64)

    def test_nonpersistent_buffer_still_casts(self):
        model = nn.Module()
        model.register_buffer("temporary", torch.tensor(1., dtype=lab.DTYPE), persistent=False)
        self.assertIn("temporary", dict(model.named_buffers()))
        self.assertNotIn("temporary", model.state_dict())
        model.float()
        self.assertEqual(model.temporary.dtype, torch.float32)

    def test_module_list_registers_but_plain_list_does_not(self):
        plain, registered = nn.Module(), nn.Module()
        plain.layers = [nn.Linear(2, 1)]
        registered.layers = nn.ModuleList([nn.Linear(2, 1)])
        self.assertEqual(list(plain.parameters()), [])
        self.assertEqual(sum(p.numel() for p in registered.parameters()), 3)

    def test_shared_parameter_deduplicates(self):
        model = nn.Module()
        model.first = nn.Parameter(torch.ones(3))
        model.second = model.first
        self.assertEqual(sum(p.numel() for p in model.parameters()), 3)
        self.assertEqual(len(list(model.named_parameters(remove_duplicate=False))), 2)

    def test_module_call_runs_forward_hook(self):
        layer = nn.Linear(1, 1)
        calls = []
        handle = layer.register_forward_hook(lambda module, inputs, output: calls.append(1))
        layer(torch.ones(1, 1))
        layer.forward(torch.ones(1, 1))
        handle.remove()
        self.assertEqual(calls, [1])


class InitializationChecks(unittest.TestCase):
    def test_gelu_values_and_derivatives_from_erf(self):
        observation = lab.activation_observations()
        result = observation["functions"]["gelu_exact"]
        for x, value, derivative in zip(observation["inputs"], result["values"], result["derivatives"]):
            cdf = .5 * (1 + math.erf(x / math.sqrt(2)))
            density = math.exp(-x*x/2) / math.sqrt(2*math.pi)
            self.assertAlmostEqual(value, x * cdf, places=13)
            self.assertAlmostEqual(derivative, cdf + x * density, places=13)
        self.assertLess(result["derivatives"][2], 0)
        self.assertGreater(result["derivatives"][4], 1)

    def test_gelu_central_difference(self):
        for x in [-2., -.5, .5, 2.]:
            h = 1e-5
            def gelu(value):
                return value * .5 * (1 + math.erf(value / math.sqrt(2)))
            numeric = (gelu(x + h) - gelu(x - h)) / (2*h)
            t = torch.tensor(x, dtype=lab.DTYPE, requires_grad=True)
            nn.GELU()(t).backward()
            self.assertAlmostEqual(numeric, t.grad.item(), places=9)

    def test_relu_zero_and_dead_unit(self):
        r = lab.activation_observations()["functions"]["relu"]
        self.assertEqual(r["derivatives"], [0., 0., 0., 0., 1., 1., 1.])
        dead = lab.symmetry_observations()["dead_relu"]
        self.assertEqual(dead["outputs"], [0., 0.])
        self.assertEqual((dead["weight_grad"], dead["bias_grad"]), (0., 0.))

    def test_saturation_and_symmetry_gradients(self):
        r = lab.activation_observations()["functions"]
        self.assertAlmostEqual(r["sigmoid"]["derivatives"][3], .25)
        self.assertLess(r["sigmoid"]["derivatives"][-1], .00034)
        self.assertLess(r["tanh"]["derivatives"][-1], 5e-7)
        same = lab.symmetry_observations()["same_units"]
        self.assertEqual(same["weight_grad"], [[4.], [4.]])
        self.assertEqual(same["bias_grad"], [4., 4.])
        self.assertEqual(same["outgoing_grad"], [[4., 4.]])
        self.assertEqual(same["weight_after_one_partial_demonstration"], [[.6], [.6]])

    def test_default_linear_distribution_and_sequence(self):
        r = lab.default_initialization_observations()
        self.assertTrue(r["matches_uniform_constructor_sequence"])
        self.assertTrue(all(abs(value) <= .5 for row in r["weight"] for value in row))
        self.assertTrue(all(abs(value) <= .5 for value in r["bias"]))
        self.assertAlmostEqual(r["default_distribution_variance"], 1 / 12)
        self.assertAlmostEqual(r["relu_kaiming_distribution_variance"], .5)

    def test_signal_exact_scale_relations_and_second_moment(self):
        r = lab.signal_observations()
        reference = r["cases"][1]
        for case in r["cases"]:
            c = case["scale"]
            for base, scaled in zip(reference["layers"], case["layers"]):
                self.assertAlmostEqual(scaled["second_moment"] / base["second_moment"],
                                       c ** (2 * base["layer"]), places=9)
                self.assertGreaterEqual(scaled["second_moment"] - scaled["mean"]**2, -1e-15)
            self.assertAlmostEqual(case["input_gradient_rms"] / reference["input_gradient_rms"],
                                   c**r["depth"], places=12)
        self.assertLess(r["cases"][0]["layers"][-1]["second_moment"], 1e-6)
        self.assertGreater(r["cases"][2]["layers"][-1]["second_moment"], 1000)

    def test_signal_seed_repeats_and_different_seed_changes(self):
        a = lab.signal_observations(batch=8, width=4, depth=2)
        b = lab.signal_observations(batch=8, width=4, depth=2)
        c = lab.signal_observations(seed=42, batch=8, width=4, depth=2)
        self.assertEqual(a, b)
        self.assertNotEqual(a["cases"], c["cases"])


class TrainingChecks(unittest.TestCase):
    def test_forward_backward_step_separation_and_identity(self):
        model = nn.Linear(1, 1, dtype=lab.DTYPE)
        with torch.no_grad():
            model.weight.zero_()
            model.bias.zero_()
        x = torch.tensor(lab.TRAIN_X, dtype=lab.DTYPE).reshape(-1, 1)
        y = torch.tensor(lab.TRAIN_Y, dtype=lab.DTYPE).reshape(-1, 1)
        optimizer = torch.optim.SGD(model.parameters(), lr=.05)
        identity = id(model.weight)
        loss = nn.MSELoss()(model(x), y)
        self.assertEqual(loss.item(), 54.75)
        self.assertEqual(model.weight.item(), 0.)
        self.assertIsNone(model.weight.grad)
        loss.backward()
        self.assertEqual(model.weight.item(), 0.)
        self.assertEqual(model.weight.grad.item(), -50.)
        optimizer.step()
        self.assertEqual(id(model.weight), identity)
        self.assertEqual(model.weight.item(), 2.5)
        self.assertEqual(model.bias.item(), .675)
        self.assertEqual(loss.item(), 54.75)
        self.assertEqual(model.weight.grad.item(), -50.)

    def test_all_100_history_rows_against_scalar_arithmetic(self):
        run = lab.regression_run()
        w = b = 0.
        for index, row in enumerate(run["history"]):
            residuals = [w*x+b-y for x, y in zip(lab.TRAIN_X, lab.TRAIN_Y)]
            loss = math.fsum(r*r for r in residuals) / 4
            gw = math.fsum(2*r*x for r, x in zip(residuals, lab.TRAIN_X)) / 4
            gb = math.fsum(2*r for r in residuals) / 4
            self.assertEqual(row["step"], index)
            for key, expected in [("weight", w), ("bias", b), ("loss", loss),
                                  ("weight_grad", gw), ("bias_grad", gb)]:
                self.assertAlmostEqual(row[key], expected, places=11)
            w -= .05 * gw
            b -= .05 * gb
            after = math.fsum((w*x+b-y)**2 for x, y in zip(lab.TRAIN_X, lab.TRAIN_Y)) / 4
            self.assertAlmostEqual(row["loss_after"], after, places=11)
            self.assertAlmostEqual(row["weight_after"], w, places=11)
            self.assertAlmostEqual(row["bias_after"], b, places=11)
        self.assertLess(run["final"]["loss"], .164)
        self.assertGreaterEqual(run["final"]["loss"], .1625 - 1e-12)
        self.assertTrue(run["final"]["gradients_cleared"])

    def test_numerical_gradients_nonzero_parameters(self):
        w = torch.tensor(.7, dtype=lab.DTYPE, requires_grad=True)
        b = torch.tensor(-.2, dtype=lab.DTYPE, requires_grad=True)
        x = torch.tensor(lab.TRAIN_X, dtype=lab.DTYPE)
        y = torch.tensor(lab.TRAIN_Y, dtype=lab.DTYPE)
        ((w*x+b-y)**2).mean().backward()
        def value(a, c):
            return math.fsum((a*xi+c-yi)**2 for xi, yi in zip(lab.TRAIN_X, lab.TRAIN_Y)) / 4
        h = 1e-5
        self.assertAlmostEqual(w.grad.item(), (value(.7+h, -.2)-value(.7-h, -.2))/(2*h), places=8)
        self.assertAlmostEqual(b.grad.item(), (value(.7, -.2+h)-value(.7, -.2-h))/(2*h), places=8)

    def test_sum_mean_none_reductions(self):
        x = torch.tensor(lab.TRAIN_X, dtype=lab.DTYPE)
        y = torch.tensor(lab.TRAIN_Y, dtype=lab.DTYPE)
        w = torch.tensor(0., dtype=lab.DTYPE, requires_grad=True)
        b = torch.tensor(0., dtype=lab.DTYPE, requires_grad=True)
        loss = nn.MSELoss(reduction="sum")(w*x+b, y)
        loss.backward()
        self.assertEqual((loss.item(), w.grad.item(), b.grad.item()), (219., -200., -54.))
        self.assertEqual(nn.MSELoss(reduction="none")(torch.zeros(4, 1), torch.ones(4, 1)).shape, (4, 1))
        self.assertEqual(nn.MSELoss()(torch.zeros(4, 3), torch.ones(4, 3)).item(), 1.)

    def test_second_step_and_accumulation_counterexample(self):
        rows = lab.regression_run(steps=2)["history"]
        self.assertAlmostEqual(rows[1]["weight_grad"], 11.55)
        self.assertAlmostEqual(rows[1]["bias_grad"], 2.85)
        self.assertAlmostEqual(rows[1]["weight_after"], 1.9225)
        self.assertAlmostEqual(rows[1]["bias_after"], .5325)
        w = torch.tensor(0., dtype=lab.DTYPE, requires_grad=True)
        b = torch.tensor(0., dtype=lab.DTYPE, requires_grad=True)
        optimizer = torch.optim.SGD([w, b], lr=.05)
        x = torch.tensor(lab.TRAIN_X, dtype=lab.DTYPE)
        y = torch.tensor(lab.TRAIN_Y, dtype=lab.DTYPE)
        ((w*x+b-y)**2).mean().backward()
        optimizer.step()
        ((w*x+b-y)**2).mean().backward()
        self.assertAlmostEqual(w.grad.item(), -38.45)
        self.assertAlmostEqual(b.grad.item(), -10.65)

    def test_repeated_step_uses_stale_grad_and_zero_grad_preserves_parameter(self):
        p = nn.Parameter(torch.tensor(2., dtype=lab.DTYPE))
        optimizer = torch.optim.SGD([p], lr=.1)
        (p*p).backward()
        optimizer.step()
        optimizer.step()
        self.assertAlmostEqual(p.item(), 1.2)
        optimizer.zero_grad(set_to_none=True)
        self.assertIsNone(p.grad)
        self.assertAlmostEqual(p.item(), 1.2)
        optimizer.step()
        self.assertAlmostEqual(p.item(), 1.2)

    def test_target_broadcast_counterexample(self):
        p = torch.tensor([[3.175], [5.675], [10.675], [13.175]], dtype=lab.DTYPE)
        y = torch.tensor(lab.TRAIN_Y, dtype=lab.DTYPE)
        self.assertEqual((p-y).shape, (4, 4))
        self.assertEqual((p-y[:, None]).shape, (4, 1))
        self.assertAlmostEqual((p-y[:, None]).square().mean().item(), 3.093125)

    def test_invalid_run_arguments_rejected(self):
        for value in [0, -1, 1.5, True, 10001]:
            with self.assertRaises(ValueError):
                lab.regression_run(steps=value)
        for value in [0, -1, math.inf, math.nan, True, "0.05"]:
            with self.assertRaises(ValueError):
                lab.regression_run(learning_rate=value)
        with self.assertRaises(FloatingPointError):
            lab.regression_run(steps=2, learning_rate=1e308)


class OutputChecks(unittest.TestCase):
    def test_save_new_directory_csv_and_no_overwrite(self):
        report = lab.make_report()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "new-run"
            lab.save_report(report, path)
            saved = json.loads((path / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(saved, report)
            with (path / "regression-history.csv").open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 100)
            self.assertEqual(float(rows[-1]["loss_after"]), report["regression"]["final"]["loss"])
            original = (path / "report.json").read_bytes()
            with self.assertRaises(FileExistsError):
                lab.save_report(report, path)
            self.assertEqual((path / "report.json").read_bytes(), original)

    def test_cli_defaults_to_no_files(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, "-X", "utf8", str(Path(lab.__file__).resolve())],
                                    cwd=directory, capture_output=True, text=True, encoding="utf-8",
                                    check=True, timeout=45)
            report = json.loads(result.stdout)
            self.assertEqual(report["modules"]["total_parameters"], 9)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    torch.set_num_threads(1)
    unittest.main(verbosity=2)
