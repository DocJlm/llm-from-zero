"""Only check the newly specified FP64-grid/FP32-boundary contract; no ODE run."""
from pathlib import Path
import json
import difflib
import numpy as np
from b_materials import identity, save_json

HERE = Path(__file__).resolve().parent


def main():
    output = HERE / "results/b-time-boundary-v1.json"
    if output.exists():
        raise FileExistsError("Preserve boundary evidence.")
    count, bad64, bad32 = 0, 0, 0
    for a, b in ((0., 1.), (.02, .98)):
        for n in (1, 2, 4, 8, 16, 32, 64, 128, 256):
            grid = [a+(b-a)*i/n for i in range(n+1)]
            grid[0], grid[-1] = a, b
            for ta, tb in zip(grid[:-1], grid[1:]):
                for c in (0., 1/3, .5, 2/3, 1.):
                    time = ta if c == 0 else (tb if c == 1 else (1-c)*ta+c*tb)
                    time32 = np.float32(time)
                    count += 1
                    bad64 += int(not (a <= time <= b))
                    bad32 += int(not (np.float32(a) <= time32 <= np.float32(b)))
    a32, b32 = float(np.float32(.02)), float(np.float32(.98))
    endpoints = {"start_FP64": .02, "start_cast_FP32": a32, "end_FP64": .98, "end_cast_FP32": b32,
                 "direct_FP32_vs_FP64_interval_rejects_start": a32 < .02,
                 "direct_FP32_vs_FP64_interval_rejects_end": b32 > .98}
    old = (HERE / "B_NUMERIC_DETAILS_V1.md").read_text(encoding="utf8").splitlines()
    new = (HERE / "B_NUMERIC_DETAILS_V2.md").read_text(encoding="utf8").splitlines()
    changes = list(difflib.SequenceMatcher(a=old, b=new).get_opcodes())
    changed = [{"old_line": i+1, "new_line": k+1, "old": old[i:j], "new": new[k:l]}
               for kind, i, j, k, l in changes if kind != "equal"]
    passed = bad64 == bad32 == 0 and endpoints["direct_FP32_vs_FP64_interval_rejects_start"] and endpoints["direct_FP32_vs_FP64_interval_rejects_end"] and len(changed) == 3
    save_json(output, {"passed": passed, "checks": 1, "scope": "targeted time contract only",
              "inputs": [identity(HERE / p) for p in ("B_NUMERIC_DETAILS_V1.md", "B_NUMERIC_DETAILS_V2.md", "b_time_boundary_check.py")],
              "stages_checked": count, "FP64_rejected": bad64, "FP32_rejected": bad32, "endpoint_fixture": endpoints,
              "revision_diff": changed, "model_runs": 0, "ODE_integrations": 0, "prior_checks_rerun": False})
    print(json.dumps({"passed": passed, "stage_times": count, "endpoint_fixture": endpoints}))
    assert passed


if __name__ == "__main__":
    main()
