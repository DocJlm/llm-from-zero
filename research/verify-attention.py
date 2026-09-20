"""Root review: compare authored loops with independent PyTorch CPU operators."""
from pathlib import Path
import hashlib
import importlib.util
import json
import torch
import torch.nn.functional as F

root = Path(__file__).resolve().parents[1]
source = root / "labs/25-attention/attention.py"
spec = importlib.util.spec_from_file_location("lesson_attention", source)
lesson = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lesson)
dtype = torch.float64
generator = torch.Generator().manual_seed(20260919)
comparisons = []
for length in [1, 2, 5]:
    for width, value_width in [(1, 3), (2, 2), (4, 2)]:
        q = torch.randn(length, width, dtype=dtype, generator=generator)
        k = torch.randn(length, width, dtype=dtype, generator=generator)
        v = torch.randn(length, value_width, dtype=dtype, generator=generator)
        for causal in [False, True]:
            expected = F.scaled_dot_product_attention(q, k, v, is_causal=causal, dropout_p=0.)
            actual = torch.tensor(lesson.attend(q.tolist(), k.tolist(), v.tolist(), causal=causal)["output"], dtype=dtype)
            torch.testing.assert_close(actual, expected, rtol=1e-12, atol=1e-12)
            comparisons.append({"length": length, "key_width": width, "value_width": value_width,
                                "causal": causal, "max_absolute_error": (actual-expected).abs().max().item()})

derivatives = {}
for causal in [False, True]:
    x = torch.tensor(lesson.X, dtype=dtype, requires_grad=True)
    value = x @ torch.diag(torch.tensor([2., 4.], dtype=dtype))
    output = F.scaled_dot_product_attention(x, x, value, is_causal=causal, dropout_p=0.)
    analytic = torch.autograd.grad(output[0, 0], x)[0][2, 0].item()
    finite_difference = lesson.future_derivative(causal=causal)
    assert abs(analytic-finite_difference) < 1e-9
    derivatives[str(causal)] = {"torch_autograd": analytic, "lesson_finite_difference": finite_difference}

# Framework RNN stores transposed weights and two biases; compare the summed bias.
x = torch.randn(4, 1, 3, dtype=dtype, generator=generator)
wx = torch.randn(3, 2, dtype=dtype, generator=generator)
wh = torch.randn(2, 2, dtype=dtype, generator=generator)
bias = torch.tensor([.2, -.3], dtype=dtype)
initial = torch.tensor([.1, -.2], dtype=dtype)
rnn = torch.nn.RNN(3, 2, dtype=dtype)
with torch.no_grad():
    rnn.weight_ih_l0.copy_(wx.T)
    rnn.weight_hh_l0.copy_(wh.T)
    rnn.bias_ih_l0.copy_(bias)
    rnn.bias_hh_l0.zero_()
    expected, _ = rnn(x, initial.reshape(1, 1, 2))
actual = torch.tensor(lesson.rnn_states(x[:, 0].tolist(), wx.tolist(), wh.tolist(), bias.tolist(), initial.tolist()), dtype=dtype)
torch.testing.assert_close(actual, expected[:, 0], rtol=1e-12, atol=1e-12)
report = {"torch": torch.__version__, "device": "cpu", "dtype": "float64",
          "seed": 20260919, "lesson_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
          "sdpa_cases": comparisons, "future_derivatives": derivatives,
          "rnn_max_absolute_error": (actual-expected[:, 0]).abs().max().item(),
          "scope": "Forward arithmetic and one input derivative only; no training or GPU benchmark."}
destination = root / "research/reading/attention-root-validation.json"
destination.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"sdpa_cases": len(comparisons), "derivatives": derivatives,
                  "rnn_max_absolute_error": report["rnn_max_absolute_error"]}, ensure_ascii=False))
