"""Run the fixed Lab60 mechanism checks once. Never trains or samples."""
import argparse
import json
import traceback
from pathlib import Path

import torch
import checks
import mechanisms
import oracle


def save(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    args=parser.parse_args()
    out=Path(args.output_dir).resolve()
    # Deliberately outside the failure writer: an existing directory must not
    # receive even a failure file, since it belongs to a prior run.
    out.mkdir(parents=True, exist_ok=False)
    try:
        torch.set_num_threads(1)
        fixture=oracle.load_fixture()
        identity=oracle.identity_bundle()
        save(out/"identity.json",identity)
        observations, fd, results=checks.run(fixture)
        report={"schema":"lab60-report-v1", "status":"passed", "identity":identity,
                "fixture":fixture, "observations":observations, "finite_differences":fd,
                "core_checks":results,
                "execution":{"autograd_calls":mechanisms.AUTOGRAD_CALLS,
                             "distinct_difference_coordinates":6,
                             "difference_scalar_evaluations":12,
                             "optimizer_steps":0,"critic_updates":0,"random_draws":0}}
        save(out/"report.json",report)
        print(json.dumps({"status":"passed", "core_checks":len(results),
                          "autograd_calls":mechanisms.AUTOGRAD_CALLS,
                          "finite_difference_coordinates":len(fd),
                          "max_finite_difference_error":max(x["absolute_error"] for x in fd)}))
    except Exception as exc:
        save(out/"failure.json",{"status":"failed","error_type":type(exc).__name__,
                                "error":str(exc),"traceback":traceback.format_exc(),
                                "autograd_calls":mechanisms.AUTOGRAD_CALLS})
        raise


if __name__=="__main__":
    main()
