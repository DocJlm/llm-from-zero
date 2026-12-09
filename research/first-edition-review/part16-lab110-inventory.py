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
    resume_file = HERE/"part16-lab110-d03-audit.json"
    resume = read(resume_file)
    for subdir in ("environment-v2","d02-v1","d03-v2"):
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
            elif job["group"]=="D02":
                assert result["gradient_pass"]
                assert audit["jobs"][name]["manifest_sha256"]==sha(path) and audit["jobs"][name]["passed"]
                updates = result["reference_updates"]+result["candidate_updates"]
                assert updates==job["optimizer_updates"]
                dependency, = job["depends_on"]
                assert read(path.parent/"identity.json")["dependency_sha256"]==registered[dependency]["manifest_sha256"]
            else:
                assert job["group"]=="D03" and result["same_state"]
                dependency,=job["depends_on"]
                assert read(path.parent/"identity.json")["d02_sha256"]==registered[dependency]["manifest_sha256"]
                proof=resume["jobs"][name]
                assert proof["manifest_sha256"]==sha(path) and proof["suffix_equal"]==13
                assert proof["final_state"]==result["final_sha256"] and len(proof["faults"])==7
                updates=result["actual_updates"]
                assert updates==job["optimizer_updates"]==40
            registered[name]=dict(manifest=path.relative_to(ROOT).as_posix(),manifest_sha256=sha(path),updates=updates)
    assert len(registered)==66 and sum(r["updates"] for r in registered.values())==audit["updates"]+resume["updates"]==1536
    next_checks=[j["id"] for j in jobs.values() if j["group"]=="D05" and set(j["depends_on"])<=registered.keys()]
    assert len(next_checks)==32
    failed, = (RECORD/"d02-bootstrap-failed").glob("*/result.json")
    failure = read(failed)
    assert failure["status"]=="failed" and failure["reference_updates"]==failure["candidate_updates"]==0
    launch_errors=[]
    for source in sorted((RECORD/"d03-v1").glob("*/result.json")):
        first=read(source)
        assert first["status"]=="failed" and first["logged_updates"]=={} and first["job"] in registered
        launch_errors.append(source.relative_to(ROOT).as_posix())
    assert len(launch_errors)==2
    return dict(plan_sha256=sha(spec),d02_audit_sha256=sha(auditfile),d03_audit_sha256=sha(resume_file),
                planned=len(jobs),recorded_complete=len(registered),retained_launcher_failures=launch_errors,
                completed_by_group=dict(Counter(jobs[n]["group"] for n in registered)),
                planned_by_group=plan["counts_by_group"],registered=registered,eligible_cpu_training_profiles=next_checks,
                retained_initial_failure=failed.relative_to(ROOT).as_posix(),earlier_environment="environment-v1",
                scope="D01, D02 and D03 single-process CPU only. Earlier attempts are not extra jobs. B and C formal jobs not run.")


if __name__=="__main__":
    snapshot=collect()
    (HERE/"part16-lab110-inventory.json").write_bytes((json.dumps(snapshot,indent=2)+"\n").encode())
    print(snapshot["completed_by_group"],snapshot["recorded_complete"],"of",snapshot["planned"])
