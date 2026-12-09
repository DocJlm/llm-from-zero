"""Join versioned D evidence to the immutable plan. Do not infer completed work from design checks."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/"labs/110-diffusion-transformer"
RECORD = HERE/"part16-lab110"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def collect():
    spec = LAB/"d-plan-v1.json"
    plan = read(spec)
    auditfile = HERE/"part16-lab110-d02-audit.json"
    audit = read(auditfile)
    jobs = {j["id"]:j for j in plan["jobs"]}
    assert len(jobs)==len(plan["jobs"])==660
    registered = {}
    for subdir in ("environment-v2","d02-v1"):
        for path in sorted((RECORD/subdir).glob("*/manifest.json")):
            name = path.parent.name
            job = jobs[name]
            binding = read(path.parent/"plan.json")
            assert name not in registered and binding.get("job",binding.get("frozen"))==job
            result = read(path.parent/"result.json")
            assert name==result["job"] and result["status"]=="completed"
            assert sha(path.parent/"result.json")==read(path)["result.json"]["sha256"]
            if job["group"]=="D01":
                assert result["capabilities"]["fp32"]=="pass" and result["repetitions"]==2
                assert result["capabilities"]["strict_determinism_probed_ops"]=="pass"
                updates = result["optimizer_updates"]
            else:
                assert job["group"]=="D02" and result["gradient_pass"]
                assert audit["jobs"][name]["manifest_sha256"]==sha(path) and audit["jobs"][name]["passed"]
                updates = result["reference_updates"]+result["candidate_updates"]
                assert updates==job["optimizer_updates"]
                dependency, = job["depends_on"]
                assert read(path.parent/"identity.json")["dependency_sha256"]==registered[dependency]["manifest_sha256"]
            registered[name]=dict(manifest=path.relative_to(ROOT).as_posix(),manifest_sha256=sha(path),updates=updates)
    assert len(registered)==34 and sum(r["updates"] for r in registered.values())==audit["updates"]==256
    next_checks=[j["id"] for j in jobs.values() if j["group"]=="D03" and set(j["depends_on"])<=registered.keys()]
    assert len(next_checks)==32
    failed, = (RECORD/"d02-bootstrap-failed").glob("*/result.json")
    failure = read(failed)
    assert failure["status"]=="failed" and failure["reference_updates"]==failure["candidate_updates"]==0
    return dict(plan_sha256=sha(spec),d02_audit_sha256=sha(auditfile),planned=len(jobs),recorded_complete=len(registered),
                completed_by_group=dict(Counter(jobs[n]["group"] for n in registered)),
                planned_by_group=plan["counts_by_group"],registered=registered,eligible_cpu_resume_diagnostics=next_checks,
                retained_initial_failure=failed.relative_to(ROOT).as_posix(),earlier_environment="environment-v1",
                scope="D01 and D02 single-process CPU only. Earlier attempts are not extra jobs. B and C formal jobs not run.")


if __name__=="__main__":
    snapshot=collect()
    (HERE/"part16-lab110-inventory.json").write_bytes((json.dumps(snapshot,indent=2)+"\n").encode())
    print(snapshot["completed_by_group"],snapshot["recorded_complete"],"of",snapshot["planned"])
