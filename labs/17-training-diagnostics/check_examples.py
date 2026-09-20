"""Behavior, numerical and resource-boundary checks for Lab 17."""

import copy
import math
from pathlib import Path
import tempfile

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import training_diagnostics as lab


def raises(error, callback):
    try:
        callback()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def main():
    lab.configure()
    checked = []
    x, y = lab.data()
    assert x.shape == (9, 3) and y.shape == (9,) and y.dtype == torch.long
    assert lab.feature_rows() == [[2,0,0],[1,0,0],[2,1,0],[0,2,0],[0,2,0],
                                  [1,1,0],[0,0,2],[0,0,2],[0,2,1]]
    assert torch.bincount(y).tolist() == [3,3,3]
    checked.append("all original keyword features, class order and target shape")

    model = lab.make_model()
    assert sum(p.numel() for p in model.parameters()) == 59
    assert "feature_scale" in model.state_dict() and "feature_scale" not in dict(model.named_parameters())
    checked.append("59 trainable parameters and a separate registered buffer")

    loss = F.cross_entropy(model(x), y)
    loss.backward()
    p = model.hidden.weight
    analytic = p.grad[0, 0].item()
    value = p[0, 0].item()
    with torch.no_grad():
        p[0, 0] = value + 1e-6
        plus = F.cross_entropy(model(x), y).item()
        p[0, 0] = value - 1e-6
        minus = F.cross_entropy(model(x), y).item()
        p[0, 0] = value
    assert math.isclose(analytic, (plus-minus)/2e-6, rel_tol=1e-6, abs_tol=1e-8)
    checked.append("one hidden weight analytic derivative agrees with central difference")

    good = lab.fit_fixed_batch(lab.make_model(), x, y, .2, 250)
    assert good["final_metrics"]["accuracy"] == 1.
    assert good["final_metrics"]["loss"] < .03 < good["initial_metrics"]["loss"]
    assert all(row["gradient_norm"] > 0 and row["update_norm"] > 0 for row in good["history"])
    for row in good["history"]:
        assert math.isclose(row["update_norm"], .2*row["gradient_norm"], rel_tol=1e-10, abs_tol=1e-12)
    checked.append("specified tiny batch fits; plain SGD update norm equals lr times gradient norm")

    zero = lab.fit_fixed_batch(lab.make_model(), x, y, 0., 10)
    assert zero["initial_parameters"] == good["initial_parameters"]
    assert zero["final_metrics"] == zero["initial_metrics"]
    assert all(row["gradient_norm"] > 0 and row["update_norm"] == 0 for row in zero["history"])
    checked.append("same initialization with zero lr: nonzero gradients but no update or learning")

    permutation = torch.randperm(9, generator=torch.Generator().manual_seed(811))
    shuffled_y = y[permutation]
    conflicts = lab.conflict_summary(x, shuffled_y)
    assert conflicts["deterministic_accuracy_upper_bound"] == 7/9
    assert math.isclose(conflicts["unrestricted_distribution_ce_lower_bound"], 4*math.log(2)/9)
    shuffled = lab.fit_fixed_batch(lab.make_model(), x, shuffled_y, .2, 250)
    assert shuffled["final_metrics"]["accuracy"] <= 7/9
    assert shuffled["final_metrics"]["loss"] >= conflicts["unrestricted_distribution_ce_lower_bound"]
    checked.append("identical-feature contradictory labels impose the hand-computed ceiling and loss floor")

    lookup = nn.Linear(9, 3, dtype=torch.float64)
    with torch.no_grad():
        lookup.weight.zero_()
        lookup.bias.zero_()
    memorized = lab.fit_fixed_batch(lookup, torch.eye(9, dtype=torch.float64), shuffled_y, 1., 150)
    assert memorized["final_metrics"]["accuracy"] == 1.
    assert memorized["final_metrics"]["loss"] < .05
    checked.append("the very same shuffled labels are memorized with unique ID features")

    probes = lab.disconnect_probes()
    grads = probes["detached_hidden_gradients"]
    assert grads["hidden.weight"]["is_none"] and grads["hidden.bias"]["is_none"]
    assert grads["output.weight"]["norm"] > 0 and not grads["output.bias"]["is_none"]
    assert not probes["detached_loss_requires_grad"] and probes["detached_backward_error"]
    checked.append("partial detach freezes upstream path; complete detach makes backward invalid")

    wrong = probes["wrong_optimizer"]
    assert wrong["gradient_norm"] > 0 and not wrong["parameters_changed"]
    assert not wrong["optimizer_parameter_ids_match"]
    checked.append("optimizer pointing at another model cannot update the model with gradients")

    a = torch.tensor(2., dtype=torch.float64, requires_grad=True)
    b = torch.tensor(0., dtype=torch.float64, requires_grad=True)
    (b*a).backward()
    assert a.grad is not None and a.grad.item() == 0
    c = torch.tensor(1., dtype=torch.float64, requires_grad=True)
    assert c.grad is None
    checked.append("a true zero derivative is distinguishable from a missing gradient")

    for value in [float("nan"), float("inf"), -float("inf")]:
        raises(FloatingPointError, lambda: lab.finite("bad", torch.tensor([value])))
    lab.finite("fine", torch.tensor([0., -1., 3.]))
    checked.append("finite guard rejects NaN and both infinities")

    numbers = lab.numerical_probes()
    assert numbers["unstable_bce"]["naive_loss"] == "inf"
    assert numbers["unstable_bce"]["stable_loss"] == 1000.
    assert numbers["unstable_bce"]["stable_gradient"] == [-1.]
    assert numbers["finite_forward_bad_backward"]["forward"] == 0.
    assert numbers["finite_forward_bad_backward"]["gradient"] == "nan"
    assert "SqrtBackward" in numbers["finite_forward_bad_backward"]["anomaly_error"]
    checked.append("finite loss does not imply finite gradient; stable logits loss avoids log-zero")

    clip = numbers["clip"]
    assert clip["returned_preclip_norm"] == 5.
    np.testing.assert_allclose(clip["gradient_after"], np.array([3.,4.])*2/(5+1e-6), rtol=0, atol=1e-15)
    p = nn.Parameter(torch.ones(1, dtype=torch.float64))
    p.grad = torch.tensor([float("nan")], dtype=torch.float64)
    raises(RuntimeError, lambda: nn.utils.clip_grad_norm_([p], 1., error_if_nonfinite=True))
    checked.append("gradient clipping follows total-norm scaling and rejects non-finite inputs")

    source = torch.tensor([1., 2.], dtype=torch.float32)
    assert source.to("cpu") is source
    converted = source.to(torch.float64)
    assert converted.dtype == torch.float64 and source.dtype == torch.float32
    converted[0] = 9
    assert source[0].item() == 1
    forced_copy = source.to("cpu", copy=True)
    assert forced_copy.data_ptr() != source.data_ptr()
    checked.append("Tensor.to returns conversion; matching dtype/device can return same tensor")

    migrated = lab.make_model(torch.float32)
    migrated.plain_tensor = torch.ones(3)
    assert migrated.to(dtype=torch.float64) is migrated
    assert migrated.hidden.weight.dtype == migrated.feature_scale.dtype == torch.float64
    assert migrated.plain_tensor.dtype == torch.float32
    raises(RuntimeError, lambda: migrated.hidden(torch.ones(1,3,dtype=torch.float32)))
    checked.append("Module.to mutates parameters/buffers, not ordinary attributes; mixed dtype fails")

    correctness = lab.device_correctness(torch.device("cpu"))
    assert correctness["passed"] and correctness["cpu_logits"] == correctness["target_logits"]
    assert correctness["cpu_after"] == correctness["target_after"]
    checked.append("identical float32 CPU states agree in logits, loss, gradients and first update")

    assert str(lab.choose_device("cpu")) == "cpu"
    raises(ValueError, lambda: lab.choose_device("invalid"))
    if not torch.cuda.is_available():
        raises(RuntimeError, lambda: lab.choose_device("cuda"))
    if not torch.backends.mps.is_available():
        raises(RuntimeError, lambda: lab.choose_device("mps"))
    checked.append("explicit unavailable device is rejected rather than silently called a GPU run")

    timing = lab.timed_forward(torch.device("cpu"), iterations=3, repeats=3, warmup=1)
    assert timing["batch_shape"] == [288,3] and all(t > 0 for t in timing["seconds_per_repeat"])
    assert timing["median_seconds_per_forward"] == sorted(timing["seconds_per_forward"])[1]
    assert math.isfinite(timing["output_checksum"])
    raises(ValueError, lambda: lab.timed_forward(torch.device("cpu"), iterations=0))
    checked.append("timing stores every repetition and median; no invented speed threshold")

    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)/"new"
        minimal = {k: good for k in ["good", "zero_lr", "shuffled_features", "id_memorization"]}
        lab.save_output(directory, minimal)
        old = (directory/"report.json").read_bytes()
        raises(FileExistsError, lambda: lab.save_output(directory, minimal))
        assert (directory/"report.json").read_bytes() == old
    checked.append("new-directory output preserves existing report on repeat")

    print(f"{len(checked)} focused checks passed")
    for name in checked:
        print("-", name)


if __name__ == "__main__":
    main()
