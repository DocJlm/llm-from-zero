"""Compare current and historical CLI decisions on the same actual validation directories."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import HERE, ROOT, digest, read, write

PLAN = HERE/"lab113-selection-plan.json"


def compare(work):
    plan = read(PLAN)
    lab = ROOT/plan["lab"]
    env = {**os.environ, "PYTHONPATH":str(lab), "PYTHONUTF8":"1", "PYTHONDONTWRITEBYTECODE":"1",
           "CUDA_VISIBLE_DEVICES":"", "OMP_NUM_THREADS":"1", "MKL_NUM_THREADS":"1"}
    stages = plan["steps"]
    curve = json.loads(subprocess.check_output([sys.executable, "-B", str(lab/"read_selection_curve.py"),
                                               "--run", str(work), "--json"], env=env))
    best = curve["chosen_step"]
    # The last case is explicitly post hoc. It illustrates the consequence of dropping the observed winner.
    cases = {"complete":stages, "reverse":stages[::-1], "omit_600":[n for n in stages if n != 600],
             "duplicate_800":[800 if n==600 else n for n in stages], "only_200":[200]}
    if best is not None:
        cases["omit_observed_winner"] = [n for n in stages if n != best]
    with TemporaryDirectory(prefix="lab113-compare-") as tmp:
        base = Path(tmp)
        old = base/"old_selector.py"
        old.write_bytes(subprocess.check_output(["git","show",plan["source_base"]+":"+plan["lab"]+"/b_select_complete_v1.py"], cwd=ROOT))
        current = lab/"b_select_complete_v2.py"
        def run(item):
            generation, script, name, steps = item
            target = base/(generation+"-"+name)
            dirs = [str(work/f"val-{n:04d}") for n in steps]
            result = subprocess.run([sys.executable,"-B",script,"--runs",*dirs,"--output",target],
                                    capture_output=True,env=env,timeout=180)
            accepted = (target/"selection.json").is_file()
            assert accepted == (result.returncode == 0) and (target/"failure.json").is_file() != accepted
            if generation == "current" and name not in ("complete","reverse"):
                assert not accepted
            record = dict(selector=generation, case=name, submitted=steps, exit=result.returncode)
            if accepted:
                decision = read(target/"selection.json")
                record["chosen"] = decision["chosen"]["step"]
                if generation == "current":
                    assert decision["validation_checkpoints"] == stages and decision["chosen"]["step"] == best
            else:
                record["reason"] = read(target/"failure.json")["error"].splitlines()[-1]
            return record
        items = [(generation, script, name, steps) for generation,script in [("historical",old),("current",current)] for name,steps in cases.items()]
        with ThreadPoolExecutor(max_workers=2) as pool:
            comparisons = list(pool.map(run, items))
        if best is not None:
            assert all(r["chosen"]==best for r in comparisons if r["case"] in ("complete","reverse"))
        completion = read(work/"train/completion.json")
        updates = [json.loads(line) for line in (work/"train/updates.jsonl").read_bytes().splitlines()]
        assert completion["optimizer_calls_this_run"] == plan["updates"]
        assert [row["step"] for row in updates] == list(range(1,plan["updates"]+1))
        execution = read(work/"execution.json")
        assert execution["plan_sha256"] == digest(PLAN)
        return dict(plan_commit="7098c8706b4cee7f1c4c03abd7a01c9fd0115756", plan_sha256=digest(PLAN),
                    selectors={"historical":digest(old),"current":digest(current)}, started_utc=execution["started_utc"],
                    training=completion, training_log_sha256=digest(work/"train/updates.jsonl"), train_seconds=execution["train"]["seconds"],
                    sampling=[{"step":n,"seconds":r["seconds"],"sample_sha256":digest(work/f"val-{n:04d}"/"sample.json")}
                              for n,r in zip(stages,execution["validation"],strict=True)], curve=curve, comparisons=comparisons)


if __name__ == "__main__":
    report = compare(Path(sys.argv[1]).resolve(strict=True))
    write(HERE/"selection-steps-decisions.json", report)
    print([(r["selector"],r["case"],r.get("chosen",r.get("reason"))) for r in report["comparisons"]])
