"""Small numerical and behavioral checks; no neural-network training."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import warnings
import numpy as np
import torch
import torch_basics as b


class TorchBasicsChecks(unittest.TestCase):
    def test_hand_xor_and_numpy_agreement(self):
        result = b.xor_outputs()
        self.assertEqual(result["predicted"], b.LABELS)
        self.assertEqual(result["logits"], [-1, 1, 1, -1])
        X, W1, W2 = np.array(b.POINTS), np.array(b.W1), np.array(b.W2)
        expected = np.maximum(X @ W1 + b.B1, 0) @ W2 + b.B2
        np.testing.assert_array_equal(expected[:, 0], result["logits"])
        self.assertFalse(result["training_performed"])
        self.assertEqual(result["shapes"], [[4, 2], [4, 2], [4, 1]])

    def test_affine_corner_identity_and_composition(self):
        # This checks the identity used in the proof, not an exhaustive search of real weights.
        for weights in ([2, -3, .7], [-.2, .8, -1], [0, 0, 0]):
            w1, w2, bias = weights
            scores = [w1 * x + w2 * y + bias for x, y in b.POINTS]
            self.assertAlmostEqual(scores[0] + scores[3], scores[1] + scores[2])
            self.assertNotEqual([int(z >= 0) for z in scores], b.LABELS)
        result = b.affine_composition()
        self.assertTrue(result["equal"])
        self.assertEqual(result["merged_w"], [[-1.], [2.]])
        self.assertEqual(result["merged_b"], [4.5])
        self.assertEqual(result["outputs"], [4.5, 3.5, 6.5, 5.5])

    def test_xor_continuous_extension_and_input_boundary(self):
        result = b.xor_outputs([[.2, .8], [3, 0]])
        np.testing.assert_allclose(result["logits"], [.2, 5], atol=1e-14)
        for points in ([], [1, 2], [[1, 2, 3]], [[float("nan"), 0]]):
            with self.assertRaises(ValueError):
                b.xor_outputs(points)

    def test_without_relu_hand_network_collapses(self):
        X, W1, W2 = b.tensor(b.POINTS), b.tensor(b.W1), b.tensor(b.W2)
        logits = (X @ W1 + b.tensor(b.B1)) @ W2 + b.tensor(b.B2)
        torch.testing.assert_close(logits, torch.full((4, 1), -1., dtype=b.DTYPE))

    def test_dtype_device_shape_and_wrong_broadcast(self):
        result = b.dtype_and_shapes()
        self.assertEqual(result["input_dtype"], "torch.float64")
        self.assertEqual(result["label_dtype"], "torch.int64")
        self.assertEqual(result["device"], "cpu")
        self.assertEqual(result["wrong_residual_shape"], [4, 4])
        self.assertEqual(result["aligned_residual_shape"], [4])
        self.assertEqual(result["column_mean"], [.5, .5])
        self.assertEqual(result["column_mean_keepdim_shape"], [1, 2])

    def test_dtype_mismatch_and_scalar_item_rejected(self):
        with self.assertRaises(RuntimeError):
            torch.ones(2, 2, dtype=torch.float32) @ torch.ones(2, 1, dtype=torch.float64)
        with self.assertRaises(RuntimeError):
            torch.tensor([1., 2.]).item()

    def test_numpy_shared_copy_clone_and_return_alias(self):
        result = b.storage_demo()
        first = result["after_two_writes"]
        self.assertEqual(first["numpy"], [9, 8, 3])
        self.assertEqual(first["shared"], [9, 8, 3])
        self.assertEqual(first["tensor_copy"], [1, 2, 3])
        self.assertEqual(first["clone"], [1, 2, 3])
        self.assertEqual(result["after_numpy_return_write"], [9, 8, 7])
        self.assertTrue(result["negative_stride_rejected"])
        self.assertEqual(result["reversed_copy"], [3, 2, 1, 0])

    def test_transpose_layout_reshape_copy_in_this_case(self):
        result = b.layout_demo()
        self.assertEqual(result["A_stride"], [3, 1])
        self.assertEqual(result["T_stride"], [1, 3])
        self.assertFalse(result["T_contiguous"])
        self.assertTrue(result["view_failed_for_T"])
        self.assertEqual(result["T_reshape"], [0, 3, 1, 4, 2, 5])
        self.assertTrue(result["T_reshape_is_copy_here"])
        self.assertEqual(result["packed_stride"], [2, 1])

    def test_noncontiguous_view_alias_and_contiguous_identity(self):
        original = torch.arange(12).reshape(3, 4)
        sliced = original[:, ::2]
        flat = sliced.view(-1)
        self.assertFalse(sliced.is_contiguous())
        self.assertEqual(sliced.stride(), (4, 2))
        self.assertEqual(flat.stride(), (2,))
        flat[0] = 100
        self.assertEqual(original[0, 0].item(), 100)
        self.assertIs(original.contiguous(), original)
        self.assertIs(original.to(device="cpu", dtype=original.dtype), original)

    def test_reshape_is_not_transpose(self):
        A = torch.arange(6).reshape(2, 3)
        self.assertEqual(A.reshape(3, 2).tolist(), [[0, 1], [2, 3], [4, 5]])
        self.assertEqual(A.T.tolist(), [[0, 3], [1, 4], [2, 5]])
        self.assertFalse(torch.equal(A.reshape(3, 2), A.T))

    def test_chain_leaf_retained_gradient(self):
        result = b.chain_demo()
        self.assertTrue(result["before_grad_none"])
        self.assertEqual(result["leaves"], [True, False, False])
        self.assertEqual((result["loss"], result["u_grad"], result["w_grad"]), (49, 14, 42))

    def test_nonleaf_default_grad_and_dtype_conversion(self):
        w = torch.tensor(2., dtype=torch.float32, requires_grad=True)
        cast = w.to(torch.float64)
        self.assertFalse(cast.is_leaf)
        (cast * 3).backward()
        self.assertEqual(w.grad.item(), 3)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            self.assertIsNone(cast.grad)
        with self.assertRaises(RuntimeError):
            torch.tensor(2, dtype=torch.int64, requires_grad=True)

    def test_branch_gradient_and_difference(self):
        result = b.branch_demo()
        self.assertEqual(result["loss"], 100)
        self.assertEqual(result["gradient"], 140)
        self.assertEqual(result["manual_gradient"], 140)
        self.assertAlmostEqual(result["central_difference"], 140, places=6)
        for value in (-.7, .3, 1.7):
            x = torch.tensor(value, dtype=b.DTYPE, requires_grad=True)
            b.branch_function(x).backward()
            h = 1e-5
            expected = (b.branch_function(value + h) - b.branch_function(value - h)) / (2 * h)
            self.assertAlmostEqual(x.grad.item(), expected, places=6)

    def test_relu_zero_is_an_implementation_convention(self):
        result = b.branch_demo()
        self.assertEqual(result["relu_gradient_convention"], [0, 0, 1])
        # Do not use a central finite difference at the non-differentiable zero point.

    def test_fresh_graph_accumulation_and_clearing(self):
        self.assertEqual(b.accumulation_demo()["gradients"], [4, 8, 4, 4])

    def test_reusing_freed_square_graph_raises(self):
        x = torch.tensor(2., dtype=b.DTYPE, requires_grad=True)
        loss = (3 * x + 1) ** 2
        loss.backward()
        with self.assertRaises(RuntimeError):
            loss.backward()

    def test_detach_vs_clone_gradient_and_storage(self):
        result = b.detaching_demo()
        self.assertEqual(result["detached_value"], result["cloned_value"])
        self.assertEqual((result["detached_gradient"], result["cloned_gradient"]), (4, 8))
        self.assertEqual(result["source_after_detached_write"], [9, 2])
        self.assertEqual(result["detached_clone_after_write"], [1, 2])

    def test_no_grad_does_not_clear_or_change_leaf_flag(self):
        x = torch.tensor(2., dtype=b.DTYPE, requires_grad=True)
        (x ** 2).backward()
        with torch.no_grad():
            out = x * 3
            explicit = torch.tensor(1., requires_grad=True)
        self.assertFalse(out.requires_grad)
        self.assertTrue(x.requires_grad)
        self.assertTrue(explicit.requires_grad)
        self.assertEqual(x.grad.item(), 4)

    def test_inplace_leaf_update_requires_untracked_context(self):
        x = torch.tensor(2., dtype=b.DTYPE, requires_grad=True)
        with self.assertRaises(RuntimeError):
            x.add_(1)
        with torch.no_grad():
            x.add_(1)
        self.assertEqual(x.item(), 3)
        self.assertTrue(x.is_leaf)

    def test_regression_first_step_manual_and_numpy(self):
        result = b.regression_first_step()
        initial, after = result["initial"], result["after_one_update"]
        self.assertEqual((initial["loss"], initial["w_grad"], initial["b_grad"]), (54.75, -50, -13.5))
        self.assertEqual((after["w"], after["b"]), (2.5, .675))
        x, y = np.array(result["x"]), np.array(result["y"])
        expected = np.mean((after["w"] * x + after["b"] - y) ** 2)
        self.assertAlmostEqual(after["loss"], expected, places=13)
        self.assertAlmostEqual(after["loss"], 3.093125, places=12)
        self.assertEqual(after["grads_cleared"], [True, True])
        self.assertEqual(after["leaves"], [True, True])
        self.assertEqual(result["updates_performed"], 1)

    def test_vector_backward_seed_and_missing_seed_error(self):
        self.assertEqual(b.vector_backward()["gradient"], [2, 12])
        x = torch.tensor([1., 2.], dtype=b.DTYPE, requires_grad=True)
        with self.assertRaises(RuntimeError):
            (x ** 2).backward()
        (x ** 2).backward(b.tensor([2, -1]))
        torch.testing.assert_close(x.grad, b.tensor([4, -4]))

    def test_report_and_persistence_refuse_overwrite(self):
        result = b.report()
        self.assertEqual(result["xor"]["training_performed"], False)
        self.assertEqual(result["regression"]["updates_performed"], 1)
        self.assertEqual(result["environment"]["device"], "cpu")
        with tempfile.TemporaryDirectory(prefix="torch-basics-check-") as temp:
            directory = Path(temp) / "run"
            path = b.save_report(result, directory)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), result)
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                b.save_report(result, directory)
            self.assertEqual(path.read_bytes(), original)

    def test_default_cli_creates_no_result_files(self):
        with tempfile.TemporaryDirectory(prefix="torch-basics-cli-") as temp:
            completed = subprocess.run(
                [sys.executable, "-X", "utf8", str(Path(b.__file__).resolve())],
                cwd=temp, capture_output=True, text=True, encoding="utf-8", check=True)
            self.assertEqual(json.loads(completed.stdout)["chain_gradient"], 42)
            self.assertEqual(list(Path(temp).iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)

