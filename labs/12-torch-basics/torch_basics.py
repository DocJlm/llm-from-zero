"""CPU-only, deterministic checks of representation, storage and autograd.

XOR uses hand-specified weights, not learned weights. Regression performs exactly
one actual parameter update. No model-training history is invented.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import numpy as np
import torch

DTYPE = torch.float64
DEVICE = torch.device("cpu")
POINTS = [[0, 0], [1, 0], [0, 1], [1, 1]]
LABELS = [0, 1, 1, 0]
W1 = [[1, -1], [-1, 1]]
B1 = [0, 0]
W2 = [[2], [2]]
B2 = [-1]


def tensor(values):
    return torch.tensor(values, dtype=DTYPE, device=DEVICE)


def xor_outputs(points=POINTS):
    X = tensor(points)
    if X.ndim != 2 or X.shape[1] != 2 or X.shape[0] == 0:
        raise ValueError("points must have nonempty shape (n, 2)")
    if not torch.isfinite(X).all():
        raise ValueError("points must be finite")
    before = X @ tensor(W1) + tensor(B1)
    hidden = torch.relu(before)
    logits = hidden @ tensor(W2) + tensor(B2)
    return {
        "points": X.tolist(), "before_relu": before.tolist(),
        "hidden": hidden.tolist(), "logits": logits[:, 0].tolist(),
        "predicted": (logits[:, 0] >= 0).to(torch.int64).tolist(),
        "shapes": [list(X.shape), list(hidden.shape), list(logits.shape)],
        "parameters": {"W1": W1, "b1": B1, "W2": W2, "b2": B2},
        "training_performed": False,
    }


def affine_composition():
    X = tensor(POINTS)
    first, b1 = tensor([[1, 2, -1], [0, 1, 3]]), tensor([1, -2, 0])
    second, b2 = tensor([[2], [-1], [1]]), tensor([.5])
    staged = (X @ first + b1) @ second + b2
    merged = X @ (first @ second) + b1 @ second + b2
    return {"merged_w": (first @ second).tolist(), "merged_b": (b1 @ second + b2).tolist(),
            "outputs": merged[:, 0].tolist(), "equal": torch.equal(staged, merged)}


def dtype_and_shapes():
    X = tensor(POINTS)
    labels = torch.tensor(LABELS, dtype=torch.int64, device=DEVICE)
    logits = tensor([-1, 1, 1, -1]).reshape(4, 1)
    return {
        "input_shape": list(X.shape), "input_dtype": str(X.dtype), "device": str(X.device),
        "label_dtype": str(labels.dtype),
        "scalar_shape": list(tensor(1).shape), "scalar_item": tensor(1).item(),
        "column_mean": X.mean(dim=0).tolist(),
        "column_mean_keepdim_shape": list(X.mean(dim=0, keepdim=True).shape),
        "wrong_residual_shape": list((logits - labels).shape),
        "aligned_residual_shape": list((logits[:, 0] - labels).shape),
        "same_to_returns_self": X.to(device="cpu", dtype=DTYPE) is X,
    }


def storage_demo():
    array = np.array([1., 2., 3.], dtype=np.float64)
    shared = torch.from_numpy(array)
    copied = torch.tensor(array)
    cloned = shared.clone()
    array[0] = 9
    shared[1] = 8
    result = {"after_two_writes": {"numpy": array.tolist(), "shared": shared.tolist(),
                                  "tensor_copy": copied.tolist(), "clone": cloned.tolist()}}
    back = shared.numpy()
    back[2] = 7
    result["after_numpy_return_write"] = shared.tolist()
    reverse = np.arange(4, dtype=np.float64)[::-1]
    try:
        torch.from_numpy(reverse)
    except ValueError:
        result["negative_stride_rejected"] = True
    else:
        result["negative_stride_rejected"] = False
    result["reversed_copy"] = torch.from_numpy(reverse.copy()).tolist()
    return result


def layout_demo():
    A = torch.arange(6, dtype=DTYPE, device=DEVICE).reshape(2, 3)
    T = A.transpose(0, 1)
    try:
        T.view(-1)
    except RuntimeError:
        view_failed = True
    else:
        view_failed = False
    reshaped = T.reshape(-1)
    packed = T.contiguous()
    sliced = torch.arange(12, device=DEVICE).reshape(3, 4)[:, ::2]
    return {
        "A": A.tolist(), "A_stride": list(A.stride()), "A_contiguous": A.is_contiguous(),
        "T": T.tolist(), "T_stride": list(T.stride()), "T_contiguous": T.is_contiguous(),
        "view_failed_for_T": view_failed, "T_reshape": reshaped.tolist(),
        "T_reshape_is_copy_here": reshaped.data_ptr() != T.data_ptr(),
        "packed_stride": list(packed.stride()), "packed_flat": packed.view(-1).tolist(),
        "sliced": sliced.tolist(), "sliced_stride": list(sliced.stride()),
        "sliced_contiguous": sliced.is_contiguous(), "sliced_view": sliced.view(-1).tolist(),
    }


def chain_demo():
    w = torch.tensor(2., dtype=DTYPE, device=DEVICE, requires_grad=True)
    u = 3 * w + 1
    u.retain_grad()
    loss = u ** 2
    before_none = w.grad is None
    loss.backward()
    return {"w": w.item(), "u": u.item(), "loss": loss.item(),
            "before_grad_none": before_none, "u_grad": u.grad.item(),
            "w_grad": w.grad.item(), "leaves": [w.is_leaf, u.is_leaf, loss.is_leaf]}


def branch_function(x):
    return (x ** 2 + 3 * x) ** 2


def branch_demo():
    x = torch.tensor(2., dtype=DTYPE, device=DEVICE, requires_grad=True)
    loss = branch_function(x)
    loss.backward()
    h = 1e-5
    difference = (branch_function(2 + h) - branch_function(2 - h)) / (2 * h)
    relu_x = torch.tensor([-1., 0., 1.], dtype=DTYPE, device=DEVICE, requires_grad=True)
    torch.relu(relu_x).sum().backward()
    return {"input": 2, "loss": loss.item(), "gradient": x.grad.item(),
            "manual_gradient": 2 * (2 ** 2 + 3 * 2) * (2 * 2 + 3),
            "difference_h": h, "central_difference": difference,
            "relu_inputs": relu_x.tolist(), "relu_gradient_convention": relu_x.grad.tolist()}


def accumulation_demo():
    x = torch.tensor(2., dtype=DTYPE, device=DEVICE, requires_grad=True)
    (x ** 2).backward()
    values = [x.grad.item()]
    (x ** 2).backward()
    values.append(x.grad.item())
    x.grad.zero_()
    (x ** 2).backward()
    values.append(x.grad.item())
    x.grad = None
    (x ** 2).backward()
    values.append(x.grad.item())
    return {"input": 2, "loss": "x**2", "gradients": values,
            "meaning": ["first", "second_without_clear", "after_zero_", "after_None"]}


def detaching_demo():
    x = torch.tensor(2., dtype=DTYPE, device=DEVICE, requires_grad=True)
    a = x ** 2
    loss = a + a.detach()
    loss.backward()
    detached_value, detached_gradient = loss.item(), x.grad.item()
    x.grad = None
    a = x ** 2
    loss = a + a.clone()
    loss.backward()
    with torch.no_grad():
        untracked = x * 3
        factory = torch.tensor(1., dtype=DTYPE, device=DEVICE, requires_grad=True)
    source = tensor([1., 2.])
    alias, independent = source.detach(), source.detach().clone()
    alias[0] = 9
    return {
        "detached_value": detached_value, "detached_gradient": detached_gradient,
        "cloned_value": loss.item(), "cloned_gradient": x.grad.item(),
        "no_grad_result_requires_grad": untracked.requires_grad,
        "original_requires_grad": x.requires_grad, "factory_exception_requires_grad": factory.requires_grad,
        "source_after_detached_write": source.tolist(),
        "detached_clone_after_write": independent.tolist(),
    }


def regression_first_step():
    x, y = tensor([1, 2, 4, 5]), tensor([3, 5, 8, 11])
    w = torch.tensor(0., dtype=DTYPE, device=DEVICE, requires_grad=True)
    b = torch.tensor(0., dtype=DTYPE, device=DEVICE, requires_grad=True)
    loss = ((w * x + b - y) ** 2).mean()
    loss.backward()
    initial = {"w": w.item(), "b": b.item(), "loss": loss.item(),
               "w_grad": w.grad.item(), "b_grad": b.grad.item()}
    with torch.no_grad():
        w -= .05 * w.grad
        b -= .05 * b.grad
    w.grad = None
    b.grad = None
    new_loss = ((w * x + b - y) ** 2).mean()
    return {"x": x.tolist(), "y": y.tolist(), "learning_rate": .05,
            "initial": initial, "after_one_update": {
                "w": w.item(), "b": b.item(), "loss": new_loss.item(),
                "leaves": [w.is_leaf, b.is_leaf], "grads_cleared": [w.grad is None, b.grad is None]},
            "updates_performed": 1}


def vector_backward():
    x = torch.tensor([1., 2.], dtype=DTYPE, device=DEVICE, requires_grad=True)
    q = x ** 2
    seed = tensor([1., 3.])
    q.backward(seed)
    return {"x": x.tolist(), "q": q.tolist(), "upstream": seed.tolist(), "gradient": x.grad.tolist()}


def report():
    torch.set_num_threads(1)
    return {
        "schema_version": 1,
        "environment": {
            "python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
            "numpy_requires_python": importlib.metadata.metadata("numpy")["Requires-Python"],
            "torch_requires_python": importlib.metadata.metadata("torch")["Requires-Python"],
            "device": "cpu", "dtype": "float64", "threads": torch.get_num_threads(),
            "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        },
        "scope": "Hand-specified XOR representation; tensor behavior checks; one real regression update. No fitted XOR model.",
        "xor": xor_outputs(), "affine": affine_composition(), "dtype_shapes": dtype_and_shapes(),
        "storage": storage_demo(), "layout": layout_demo(), "chain": chain_demo(),
        "branch": branch_demo(), "accumulation": accumulation_demo(), "detach": detaching_demo(),
        "regression": regression_first_step(), "vector_backward": vector_backward(),
    }


def save_report(result, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    with (directory / "report.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    return directory / "report.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="save inputs/parameters/results in a NEW directory")
    args = parser.parse_args()
    result = report()
    summary = {
        "environment": result["environment"], "xor_logits": result["xor"]["logits"],
        "chain_gradient": result["chain"]["w_grad"], "branch_gradient": result["branch"]["gradient"],
        "accumulation": result["accumulation"]["gradients"],
        "regression_first_step": result["regression"], "vector_gradient": result["vector_backward"]["gradient"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))
    if args.output_dir is not None:
        print(f"Saved: {save_report(result, args.output_dir)}")


if __name__ == "__main__":
    main()

