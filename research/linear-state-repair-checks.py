"""Targeted Lab50 metadata repair validation; preserve original v1/v2 bytes."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/50-linear-state"
sys.path.insert(0,str(LAB))
import verify_saved


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def protected():
    freeze=json.loads((ROOT/"research/reading/linear-state-lab-freeze.json").read_text(encoding="utf-8"))
    changed={"labs/50-linear-state/verify_saved.py","labs/50-linear-state/README.md"}
    checked=[]
    for group in ("files","read_only_source_identities"):
        for entry in freeze[group]:
            p=ROOT/entry["path"]
            if entry["path"] in changed:
                p=ROOT/"research/reading/linear-state-repair-before"/p.name
            assert sha(p)==entry["sha256"] and p.stat().st_size==entry["bytes"],entry["path"]
            checked.append(entry["path"])
    independent=json.loads((ROOT/"research/reading/linear-state-independent-freeze.json").read_text(encoding="utf-8"))
    for entry in independent["files"]:
        assert sha(ROOT/entry["path"])==entry["sha256"],entry["path"]
    return {"original_freeze_files_and_sources":len(checked),"changed_originals_verified_via_archived_bytes":sorted(changed),"independent_frozen_files":len(independent["files"])}


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def main():
    before=protected()
    frozen=json.loads((LAB/"runs/cpu-fixed-v2/verification.json").read_text(encoding="utf-8"))
    current=verify_saved.verify(LAB/"runs/cpu-fixed-v2")
    numerical_fields=["verified","report_sha256","independent_errors","exact_fraction_three_steps","finite_difference_coordinates","checkpoint_prefixes"]
    assert all(current[k]==frozen[k] for k in numerical_fields)

    probe=ROOT/"research/linear-state-repair-probe"
    probe.mkdir(exist_ok=False)
    for name in ("report.json","fixture.json","linear-checkpoint-3.json","kda-checkpoint-3.json"):
        (probe/name).write_bytes((LAB/"runs/cpu-fixed-v2"/name).read_bytes())
    mutations={"schema":2,"mode":"other","mapping":"elu_plus_one","epsilon":.25,"dtype":"float32","program_sha256":"0"*64,"fixture_sha256":"0"*64}
    rejections=[]
    for mode in ("linear","kda"):
        p=probe/f"{mode}-checkpoint-3.json"
        original=p.read_bytes()
        for field,value in list(mutations.items())+[("schema",True),("epsilon",False)]:
            saved=json.loads(original)
            saved[field]=value
            write_json(p,saved)
            try:
                verify_saved.verify(probe)
            except AssertionError as exc:
                rejections.append({"mode":mode,"field":field,"bad_value":value,"rejected":True,"reason":str(exc)})
            else:
                raise AssertionError(f"accepted {mode}/{field}/{value!r}")
            finally:
                p.write_bytes(original)
    p=probe/"kda-checkpoint-3.json"
    original=p.read_bytes()
    saved=json.loads(original)
    saved["state"]["z"]=[[0.,0.],[0.,0.]]
    write_json(p,saved)
    try:
        verify_saved.verify(probe)
    except AssertionError as exc:
        rejections.append({"mode":"kda","field":"state.z","bad_value":"extra normalization state","rejected":True,"reason":str(exc)})
    else:
        raise AssertionError("accepted forbidden KDA z")
    finally:
        p.write_bytes(original)
    assert len(rejections)==19

    # Original independent counterexample now fails without changing its bytes.
    try:
        verify_saved.verify(ROOT/"research/linear-state-independent-checkpoint-probe")
    except AssertionError as exc:
        original_counterexample={"now_rejected":True,"reason":str(exc)}
    else:
        raise AssertionError("original epsilon counterexample still accepted")

    work=ROOT/"research/linear-state-repair-foreign-cwd"
    work.mkdir(exist_ok=False)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1",PYTHONUTF8="1")
    command=[sys.executable,"-B","-X","utf8",str(LAB/"verify_saved.py")]
    proc=subprocess.run(command,cwd=work,env=env,capture_output=True,text=True,encoding="utf-8",check=True)
    assert json.loads(proc.stdout)==current and not list(work.iterdir())
    saved_verification=ROOT/"research/reading/linear-state-repair-current-verification.json"
    assert not saved_verification.exists()
    proc=subprocess.run(command+["--output",str(saved_verification)],cwd=work,env=env,capture_output=True,text=True,encoding="utf-8",check=True)
    assert json.loads(proc.stdout)==current
    assert json.loads(saved_verification.read_text(encoding="utf-8"))==current
    output_sha=sha(saved_verification)
    refused=subprocess.run(command+["--output",str(saved_verification)],cwd=work,env=env,capture_output=True,text=True,encoding="utf-8")
    assert refused.returncode!=0 and "FileExistsError" in refused.stderr and sha(saved_verification)==output_sha
    after=protected()
    assert before==after
    result={"state":"passed","change":"Fixed checkpoint configuration preflight only; numeric oracle/report untouched.","verifier_sha256":sha(LAB/"verify_saved.py"),"readme_sha256":sha(LAB/"README.md"),"script_sha256":sha(Path(__file__)),"report_sha256":sha(LAB/"runs/cpu-fixed-v2/report.json"),"same_numerical_verification_fields":numerical_fields,"metadata_mutation_count":len(rejections),"metadata_rejections":rejections,"original_counterexample":original_counterexample,"foreign_cwd_default_full_json_equal":True,"foreign_cwd_no_writes":True,"saved_verification_sha256":output_sha,"existing_output_refused_and_unchanged":True,"protected_before_and_after":before,"execution_scope":"One complete valid numerical verification plus default/save/refuse CLI invocations repeat existing scalar checks; 19 metadata mutations and the original counterexample fail during early preflight. No author 19-group behavior suite rerun, no model quality or performance measurements."}
    with (ROOT/"research/reading/linear-state-repair-validation.json").open("x",encoding="utf-8") as fp:
        json.dump(result,fp,ensure_ascii=False,indent=2)
        fp.write("\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
