"""Exercise the selector using labelled arithmetic fixtures, without training or sampling."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import b_select_complete_v2 as selector


STEPS = list(range(200, 2001, 200))


def exercise(root, name, steps, expected_error=None, change=None):
    # The directory labels deliberately differ from checkpoint step numbers.
    labels = [f"fixture-{i}" for i in range(len(steps))]
    inputs = dict(zip(labels, steps, strict=True))
    profile = {"sharing":"shared", "representation":"full", "seed":11, "device":"cpu", "micro_batch":2}

    def fixture(label, cfg):
        step = inputs[label]
        meta = dict(next_step=step, checkpoint=f"analytic-step-{step}", checkpoint_sha256="fixture",
                    profile=profile.copy(), inference_device="cpu")
        metrics = {"tasks":{task:{"success_rate_all":0.5} for task in ("Q", "G", "E")}}
        metrics["tasks"]["R"] = dict(requests=96, format_valid=96, mse_count=96, mse_mean_given_format=0.125)
        if label == labels[-1] and change:
            change(meta, metrics)
        return meta, metrics

    target = root/name
    argv = ["selector", "--runs", *labels, "--output", str(target)]
    with patch.object(selector.b, "load_candidate", fixture), patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()):
        try:
            selector.main()
        except ValueError as error:
            if not expected_error or not all(fragment in str(error) for fragment in expected_error):
                raise
            failure = json.loads((target/"failure.json").read_bytes())
            assert str(error) in failure["error"] and not (target/"selection.json").exists()
            return {"case":name, "steps":steps, "accepted":False, "message":str(error)}
    assert not expected_error and not (target/"failure.json").exists()
    result = json.loads((target/"selection.json").read_bytes())
    assert result["validation_checkpoints"] == STEPS
    assert result["chosen"]["step"] == 200 and result["inference_device"] == "cpu"
    assert [v["step"] for v in result["all_candidates"]] == steps
    return {"case":name, "steps":steps, "accepted":True, "chosen":result["chosen"]["step"]}


def check():
    with TemporaryDirectory(prefix="lab113-selection-") as temporary:
        root = Path(temporary)
        cases = [
            exercise(root, "all_steps", STEPS),
            exercise(root, "reverse_order", STEPS[::-1]),
            exercise(root, "only_one", [200], ["missing=[400,", "2000]"]),
            exercise(root, "omitted_600", [n for n in STEPS if n != 600], ["missing=[600]"]),
            exercise(root, "twice_800_instead_of_600", [800 if n == 600 else n for n in STEPS],
                     ["missing=[600]", "repeated=[800]"]),
            exercise(root, "extra_copy", [*STEPS, 800], ["missing=[]", "repeated=[800]"]),
            exercise(root, "outside_schedule", [*STEPS[:-1], 2200], ["missing=[2000]", "unexpected=[2200]"]),
            exercise(root, "different_seed", STEPS, ["mix training profiles"],
                     lambda meta, _: meta["profile"].update(seed=29)),
            exercise(root, "different_device_label", STEPS, ["inference devices"],
                     lambda meta, _: meta.update(inference_device="other-fixture-device")),
            exercise(root, "incomplete_reconstruction", STEPS, ["96 format-valid"],
                     lambda _, metrics: metrics["tasks"]["R"].update(format_valid=95, mse_count=95)),
        ]
        return {"scope":"Synthetic already-loaded candidate records; exercises actual selector and output files.",
                "model_runs":0, "cases":cases}


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for this exercise.")
    print(json.dumps(check(), ensure_ascii=False, indent=2))
