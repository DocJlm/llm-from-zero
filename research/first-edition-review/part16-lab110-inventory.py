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
    profile_file = RECORD/"d05-summary/audit.json"
    profile = read(profile_file)
    assert profile["table_sha256"] == sha(profile_file.parent/"windows.csv")
    assert profile["profiles"] == 32 and profile["windows"] == 96
    for subdir in ("environment-v2","d02-v1","d03-v2","d05-v2"):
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
            elif job["group"]=="D03":
                assert result["same_state"]
                dependency,=job["depends_on"]
                assert read(path.parent/"identity.json")["d02_sha256"]==registered[dependency]["manifest_sha256"]
                proof=resume["jobs"][name]
                assert proof["manifest_sha256"]==sha(path) and proof["suffix_equal"]==13
                assert proof["final_state"]==result["final_sha256"] and len(proof["faults"])==7
                updates=result["actual_updates"]
                assert updates==job["optimizer_updates"]==40
            else:
                assert job["group"]=="D05" and result["all_repeats_identical_numerics"]
                dependency,=job["depends_on"]
                assert read(path.parent/"identity.json")["d03_sha256"]==registered[dependency]["manifest_sha256"]
                proof=profile["jobs"][name]
                assert proof["manifest_sha256"]==sha(path) and len(proof["repeats"])==3
                assert proof["median_samples_per_second"]==result["median_samples_per_second"]
                updates=result["actual_updates"]
                assert updates==job["optimizer_updates"]==180
            registered[name]=dict(manifest=path.relative_to(ROOT).as_posix(),manifest_sha256=sha(path),updates=updates)
    total=sum(r["updates"] for r in registered.values())
    assert len(registered)==98 and total==audit["updates"]+resume["updates"]+profile["warmup"]+profile["measured"]==7296
    bindings=LAB/"d-bindings-v1.json"
    edges=read(bindings)["additional_dependencies_canonical_paths"]
    training={name:sorted(set(needs)-registered.keys()) for name,needs in edges.items()
              if name.startswith(("B:ae-","B:train-"))}
    assert len(training)==66 and all(not training["B:ae-"+str(s)] for s in (101,202,303))
    assert {d for missing in training.values() for d in missing}=={f"D08-canonical-{s}" for s in (101,202,303)}
    failed, = (RECORD/"d02-bootstrap-failed").glob("*/result.json")
    failure = read(failed)
    assert failure["status"]=="failed" and failure["reference_updates"]==failure["candidate_updates"]==0
    launch_errors=[]
    for source in sorted((RECORD/"d03-v1").glob("*/result.json")):
        first=read(source)
        assert first["status"]=="failed" and first["logged_updates"]=={} and first["job"] in registered
        launch_errors.append(source.relative_to(ROOT).as_posix())
    assert len(launch_errors)==2
    early_profile, = (RECORD/"d05-v1").glob("*/result.json")
    prior=read(early_profile)
    assert prior["status"]=="failed" and prior["logged_steps"]=={} and prior["job"] in registered
    return dict(plan_sha256=sha(spec),d02_audit_sha256=sha(auditfile),d03_audit_sha256=sha(resume_file),
                d05_audit_sha256=sha(profile_file),diagnostic_updates=total,
                retained_profile_failure=early_profile.relative_to(ROOT).as_posix(),
                bindings_sha256=sha(bindings),missing_D_dependencies_of_B_training=training,
                binding_scope="Only D edges for canonical B training. No B jobs or output checks credited. Cache parity and inference remain outstanding.",
                planned=len(jobs),recorded_complete=len(registered),retained_launcher_failures=launch_errors,
                completed_by_group=dict(Counter(jobs[n]["group"] for n in registered)),
                planned_by_group=plan["counts_by_group"],registered=registered,
                retained_initial_failure=failed.relative_to(ROOT).as_posix(),earlier_environment="environment-v1",
                scope="D01, D02, D03 and D05 single-process CPU only. Earlier attempts are not extra jobs. B and C formal jobs not run.")


if __name__=="__main__":
    snapshot=collect()
    (HERE/"part16-lab110-inventory.json").write_bytes((json.dumps(snapshot,indent=2)+"\n").encode())
    print(snapshot["completed_by_group"],snapshot["recorded_complete"],"of",snapshot["planned"])
