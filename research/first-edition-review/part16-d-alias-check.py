"""Resolve shared D06 references to B reports without advancing D-specific prerequisites."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / "labs/109-latent-image-generation"


def read(f):
    return json.loads(f.read_bytes())


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def check():
    bindings = read(LAB / "d-bindings-v1.json")
    design = read(LAB / "d-plan-v1.json")
    plan = {r["id"]:r for r in design["jobs"]}
    b_plan = {r["id"]:r for r in read(LAB / "b-plan-v1.json")["jobs"]}
    inventory = read(HERE / "part16-lab109-job-inventory.json")
    resources = read(HERE / "part16-b-resources.json")
    assert digest(LAB / "b-plan-v1.json") == bindings["B_plan"]["sha256"] == inventory["plan_sha256"]
    assert resources["inventory_sha256"] == digest(HERE / "part16-lab109-job-inventory.json")
    entries = {r["job"]:r for r in inventory["jobs"]}
    def source(name):
        row = entries[name]
        assert row["status"] == "recorded_complete" and digest(ROOT / row["report"]) == row["report_sha256"]
        return {k:row[k] for k in ("job","report","report_sha256")}
    results = []
    for alias in bindings["aliases"]:
        job = plan[alias["d_job"]]
        name = alias["canonical_B_job"]
        training = b_plan[name]
        seed = job["seed"]
        assert alias["run_once"] and job["group"] == "D06" and job["alias_of"] == "Lab109-B/"+name
        assert job["evaluation_model_runs"] == job["extra_generation_slots"] == job["extra_reconstruction_slots"] == 0
        assert seed == training["seed"] == alias["seed"]
        assert job["full_updates"] == alias["updates"] == training["optimizer_updates"] == entries[name]["training_updates"]
        assert training["batch"] == alias["global_batch"] == 24
        assert job["presentations"] == training["presentations"] == resources["jobs"][name]["counts"]["training_presentations"]
        canonical = source(name)
        env = read(ROOT / canonical["report"])["binding"]["environment"]
        assert (env["device"],env["threads"],env["dtype"]) == ("cpu",1,"float32")
        route = training["route"]
        if training["group"]=="AT":
            evaluation=[source(f"AR-{route}-{seed}")]
        else:
            assert training["group"]=="DT"
            evaluation=[source(f"DE-{route}-{seed}"),source(f"S-{route}-{seed}-n64-s1-r11")]
        inputs = [source(ref.removeprefix("Lab109-B/")) for ref in job["external_prerequisites"]]
        assert all(k in plan for k in job["depends_on"])
        results.append(dict(alias=job["id"],updates=alias["updates"],canonical=canonical,evaluation=evaluation,
                            b_prerequisites=inputs,d_prerequisites_not_checked=job["depends_on"]))
    assert {r["alias"] for r in results} == {k for k,v in plan.items() if v.get("alias_of")}
    assert {r["canonical"]["job"] for r in results} == {k for k,v in b_plan.items() if v["group"] in ("AT","DT")}
    assert len(results)==design["expected"]["aliases"]==21
    updates=sum(r["updates"] for r in results)
    assert updates==design["expected"]["full_alias_updates"]==resources["counts"]["main_updates"]
    return dict(aliases_checked=len(results),updates_already_counted_under_B=updates,additional_updates=0,
                d_runs_executed=0,d_gates_verified=0,bindings_sha256=digest(LAB/"d-bindings-v1.json"),
                d_plan_sha256=digest(LAB/"d-plan-v1.json"),references=results)


if __name__=="__main__":
    result=check()
    (HERE/"part16-d-alias-check.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result["aliases_checked"],result["updates_already_counted_under_B"])
