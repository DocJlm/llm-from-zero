"""Add the batch sources to a new plan version; preserve all 936 scientific conditions."""
import argparse
from pathlib import Path
from common_v1 import LAB, canonical, identity, new_output, read, require, sha, write

NAMES = ("batch_common_v1.py", "run_rank_v1.py", "collect_batch_v1.py", "review_job_v1.py", "freeze_batch_plan_v1.py")


def freeze(parent, output):
    parent = Path(parent).resolve()
    plan = read(parent)
    require(plan["schema"] == "lab123-research-plan-v1", "parent schema")
    require(sha(canonical({k: v for k, v in plan.items() if k != "plan_sha256"})) == plan["plan_sha256"], "parent digest")
    plan.pop("plan_sha256")
    plan.update(schema="lab123-research-plan-v2", parent_plan=identity(parent),
                execution_sources=plan["execution_sources"] + [identity(LAB / name) for name in NAMES])
    plan["plan_sha256"] = sha(canonical(plan))
    output = new_output(output)
    write(output / "plan.json", plan)
    write(output / "summary.json", dict(planned_jobs=len(plan["jobs"]), actual_model_forward_calls=0,
                                       scientific_conditions_unchanged=True, plan_sha256=plan["plan_sha256"]))
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    freeze(args.parent, args.output)
