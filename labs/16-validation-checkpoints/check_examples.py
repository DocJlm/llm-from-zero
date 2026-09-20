"""Focused numerical and state-behavior checks; no remote weights or GPU."""

import copy
from pathlib import Path
import random
import tempfile

import numpy as np
import torch
from torch import nn

import validation_checkpoints as lab


def equal_nested(a, b):
    if isinstance(a, torch.Tensor):
        return isinstance(b, torch.Tensor) and torch.equal(a, b)
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal_nested(a[k], b[k]) for k in a)
    if isinstance(a, (tuple, list)):
        return type(a) is type(b) and len(a) == len(b) and all(equal_nested(x, y) for x, y in zip(a, b))
    return a == b


def raises(error, callback):
    try:
        callback()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def main():
    lab.configure()
    checked = []

    def done(name):
        checked.append(name)

    probe = lab.modes_probe()
    d, b = probe["dropout"], probe["batch_norm"]
    assert all(out in (0, 2*value) for out, value in zip(d["training_output"], d["x"]))
    assert d["eval_output"] == d["x"] and d["eval_input_gradient"] == [1.]*4
    assert not d["no_grad_requires_grad"] and d["still_training"]
    done("Dropout inverted scaling, eval identity and eval gradient")

    x = np.array(b["input"])
    mean = x.mean(0)
    variance = ((x-mean)**2).mean(0)
    np.testing.assert_allclose(b["training_output"], (x-mean)/np.sqrt(variance+b["eps"]), rtol=0, atol=1e-14)
    assert b["biased_variance"] == [1., 4.] and b["unbiased_variance"] == [2., 8.]
    np.testing.assert_allclose(b["running_mean"], .25*mean)
    np.testing.assert_allclose(b["running_var"], .75+ .25*variance*2)
    np.testing.assert_allclose(b["eval_output"], (x-np.array(b["running_mean"]))/np.sqrt(np.array(b["running_var"])+b["eps"]))
    assert b["num_batches_tracked"] == 1
    done("BN hand calculation: forward biased, running unbiased, momentum .25")

    bn = nn.BatchNorm1d(2, dtype=torch.float64)
    tensor = torch.tensor([[1., 2.], [3., 6.]], dtype=torch.float64)
    with torch.no_grad():
        bn(tensor)
    assert bn.num_batches_tracked.item() == 1
    state = copy.deepcopy(bn.state_dict())
    bn.eval()
    bn(tensor).sum().backward()
    assert bn.weight.grad is not None and equal_nested(state, bn.state_dict())
    done("no_grad does not stop BN updates; eval preserves buffers but supports gradients")

    clone = nn.BatchNorm1d(2, dtype=torch.float64)
    clone.load_state_dict(state)
    clone.eval()
    torch.testing.assert_close(clone(tensor), bn(tensor), rtol=0, atol=0)
    assert {"running_mean", "running_var", "num_batches_tracked"} <= state.keys()
    done("model state_dict restores BN persistent buffers")

    untracked = nn.BatchNorm1d(2, track_running_stats=False, dtype=torch.float64)
    train_y = untracked(tensor)
    untracked.eval()
    torch.testing.assert_close(untracked(tensor), train_y, rtol=0, atol=0)
    assert untracked.running_mean is None
    raises(ValueError, lambda: nn.BatchNorm1d(2)(torch.ones(1, 2)))
    done("untracked BN uses batch statistics in eval and one value per channel is invalid")

    trainer = lab.Trainer()
    params = copy.deepcopy(trainer.model.state_dict())
    trainer.model.train()
    trainer.model.dropout.eval()  # deliberately mixed modes
    flags = [m.training for m in trainer.model.modules()]
    rng = lab.capture_rng()
    result = lab.evaluate(trainer.model)
    assert [m.training for m in trainer.model.modules()] == flags
    assert equal_nested(rng, lab.capture_rng())
    assert equal_nested(params, trainer.model.state_dict())
    assert all(p.grad is None for p in trainer.model.parameters())
    assert result == lab.evaluate(trainer.model)
    done("validation restores all mode flags, changes no state/RNG/gradients")

    stream = lab.BatchStream()
    global_rng = torch.get_rng_state().clone()
    first = stream.next_batch()[2]
    state = stream.state_dict()
    expected = [stream.next_batch()[2] for _ in range(4)]
    resumed_stream = lab.BatchStream()
    resumed_stream.load_state_dict(state)
    assert [resumed_stream.next_batch()[2] for _ in range(4)] == expected
    assert torch.equal(global_rng, torch.get_rng_state())
    assert sorted(first + expected[0]) == [0, 1, 2, 3]
    done("permutation/cursor and generators resume across epochs without consuming global RNG")

    for replacement in [{"cursor": -1}, {"cursor": True}, {"permutation": [0, 0, 1, 2]}, {"epoch": -1}]:
        broken = {**state, **replacement}
        raises(ValueError, lambda: lab.BatchStream().load_state_dict(broken))
    done("invalid sampler states are rejected")

    trainer = lab.Trainer()
    trainer.run_until(3)
    checkpoint = trainer.checkpoint()
    decoded = lab.deserialize(lab.serialize(checkpoint))
    assert equal_nested(checkpoint, decoded)
    assert decoded["completed_steps"] == 3 and decoded["stream"]["cursor"] == 2
    assert decoded["stream"]["epoch"] == 2
    done("weights_only structured checkpoint round-trip including optimizer/RNG tensors")

    lab.restore_rng(decoded["rng"])
    expected_draws = (random.random(), np.random.random(), torch.rand(3))
    lab.restore_rng(decoded["rng"])
    actual_draws = (random.random(), np.random.random(), torch.rand(3))
    assert expected_draws[:2] == actual_draws[:2] and torch.equal(expected_draws[2], actual_draws[2])
    done("Python, NumPy and Torch next random draws all restore")

    resumed = lab.restore(decoded)
    assert resumed.scheduler.last_epoch == 3 and resumed.optimizer.param_groups[0]["lr"] == .01
    assert all("momentum_buffer" in resumed.optimizer.state[p] for p in resumed.model.parameters())
    reference = resumed.run_until(6)
    second = lab.restore(decoded)
    assert reference == second.run_until(6)
    done("restore object states and RNG last, then identical complete resumed records")

    broken_order = lab.restore(decoded)
    nn.Linear(7, 9)  # An unrelated random initialization AFTER restoring RNG is sufficient.
    assert broken_order.run_until(6) != reference
    done("random object construction after RNG restoration changes Dropout trajectory")

    snapshot = lab.Trainer()
    snapshot.run_until(1)
    frozen = snapshot.checkpoint()
    preserved = copy.deepcopy(frozen["model"])
    snapshot.run_until(2)
    assert equal_nested(frozen["model"], preserved)
    assert not equal_nested(frozen["model"], snapshot.model.state_dict())
    done("checkpoint is a deep snapshot, not a live state_dict reference")

    snapshot.model(torch.ones(2, 1, dtype=torch.float64)).sum().backward()
    raises(RuntimeError, snapshot.checkpoint)
    done("partial gradient accumulation cannot be silently saved as a clean boundary")

    for replacement in [{"schema_version": 9}, {"config": {}}, {"data_sha256": "changed"}, {"completed_steps": True}]:
        raises(ValueError, lambda: lab.restore({**decoded, **replacement}))
    done("schema, config, dataset and step mismatch fail clearly")

    report, raw = lab.demo()
    assert report["continuous"] == report["resumed"] and report["exact_history_equal"]
    assert [r["lr_used"] for r in report["continuous"]] == [.02, .02, .01, .01, .005, .005]
    done("six continuous versus three plus three updates are exactly equal")

    for key, value in report["omitted_state_controls"].items():
        assert value["max_final_parameter_difference"] > 0, key
        assert value["first_different_step"] is not None
    done("missing optimizer, scheduler, RNG or cursor produces actual divergence")

    assert report["validation_control"]["correct_validation_preserves_trajectory"]
    assert report["validation_control"]["wrong_final_parameter_difference"] > 0
    done("eval+no_grad preserves training; no_grad alone consumes Dropout randomness")

    with tempfile.TemporaryDirectory() as temporary:
        output = Path(temporary) / "fresh"
        lab.save_outputs(output, report, raw)
        original = (output / "report.json").read_bytes()
        raises(FileExistsError, lambda: lab.save_outputs(output, report, raw))
        assert (output / "report.json").read_bytes() == original
        from_disk = lab.deserialize((output / "checkpoint-step3.pt").read_bytes())
        assert lab.restore(from_disk).run_until(6) == report["continuous"][3:]
    done("disk checkpoint resumes; existing directory refused without overwriting")

    print(f"{len(checked)} focused checks passed")
    for name in checked:
        print("-", name)


if __name__ == "__main__":
    main()
