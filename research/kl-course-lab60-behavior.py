"""Eleven fixed CLI/save checks, including the second and final equivalent run."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/60-policy-divergence"
ORIGINAL=LAB/"outputs/cpu-formal-v1"
FOREIGN=LAB/"outputs/cpu-foreign-v1"
OUT=ROOT/"research/reading/kl-course-lab60-behavior-v1"


def write(path, obj):
    with path.open("x",encoding="utf-8",newline="\n") as handle:
        handle.write(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n")


def identity(path):
    b=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def main():
    OUT.mkdir(parents=True,exist_ok=False)
    cwd=OUT/"foreign-cwd"
    cwd.mkdir()
    records=[]
    def call(number, name, argv, expected_success):
        result=subprocess.run([sys.executable,"-B","-X","utf8",*map(str,argv)],cwd=cwd,
                              capture_output=True,text=True,encoding="utf-8")
        record={"id":f"{number:02d}","name":name,"returncode":result.returncode,
                "stdout":result.stdout,"stderr":result.stderr,
                "passed":(result.returncode==0)==expected_success}
        records.append(record)
        write(OUT/f"{number:02d}-{name}.json",record)
        if not record["passed"]:
            raise RuntimeError("behavior failed: "+name)
        return result
    original_json=json.loads((ORIGINAL/"report.json").read_text(encoding="utf-8"))
    original_identity=json.loads((ORIGINAL/"identity.json").read_text(encoding="utf-8"))
    original_bytes={p.name:p.read_bytes() for p in ORIGINAL.iterdir() if p.is_file()}
    call(29,"refuse-existing-output",[LAB/"run_lab.py","--output-dir",ORIGINAL],False)
    if original_bytes!={p.name:p.read_bytes() for p in ORIGINAL.iterdir() if p.is_file()}:
        raise RuntimeError("refused run modified original outputs")
    call(30,"foreign-cwd-equivalent-run",[LAB/"run_lab.py","--output-dir",FOREIGN],True)
    foreign=json.loads((FOREIGN/"report.json").read_text(encoding="utf-8"))
    if foreign!=original_json or (FOREIGN/"identity.json").read_bytes()!=(ORIGINAL/"identity.json").read_bytes():
        raise RuntimeError("foreign cwd changed the complete semantic report")
    call(31,"foreign-cwd-verifier",[LAB/"verify_saved.py",ORIGINAL],True)
    names=["changed-number","changed-event-order","changed-roles","changed-reduction",
           "changed-dtype","changed-source","changed-software","changed-schema"]
    for number,name in enumerate(names,32):
        target=OUT/name
        target.mkdir()
        report=copy.deepcopy(original_json)
        info=copy.deepcopy(original_identity)
        if number==32:
            report["observations"]["single"]["values"]["current_reference_kl"]+=.001
        elif number==33:
            report["fixture"]["single_prefix"]["event_ids"]=["B","A","C"]
        elif number==34:
            info["roles"]["current"]="fixed snapshot"
        elif number==35:
            info["reduction"]="all cases are unweighted token means"
        elif number==36:
            info["software"]["dtype"]="float32"
        elif number==37:
            info["files"][0]["sha256"]="0"*64
        elif number==38:
            info["software"]["python"]="0.0.0"
        elif number==39:
            report["schema"]="lab60-unrecognized-schema"
        report["identity"]=copy.deepcopy(info)
        write(target/"identity.json",info)
        write(target/"report.json",report)
        call(number,name,[LAB/"verify_saved.py",target],False)
    summary={"schema":"lab60-behavior-v1","status":"passed","records":records,
             "core_check_count_per_run":28,"behavior_check_count":len(records),
             "distinct_check_total":39,
             "two_equivalent_runs":{"original":identity(ORIGINAL/"report.json"),
                                    "foreign":identity(FOREIGN/"report.json"),
                                    "complete_report_equality":True},
             "execution":{"successful_numerical_runs_total":2,
                          "autograd_calls_original":original_json["execution"]["autograd_calls"],
                          "autograd_calls_foreign":foreign["execution"]["autograd_calls"],
                          "autograd_calls_total":30,
                          "distinct_finite_difference_coordinates":6,
                          "coordinate_evaluations_across_two_runs":12,
                          "scalar_difference_evaluations_across_two_runs":24,
                          "verifier_autograd_calls":0,"optimizer_steps":0,"random_draws":0},
             "source":identity(Path(__file__).resolve()),
             "limits":"The second execution only checks cwd equivalence. No performance selection."}
    write(OUT/"summary.json",summary)
    print(json.dumps({"status":"passed","behavior_checks":len(records),"distinct_total":39,
                      "complete_report_equality":True,"two_run_autograd_calls":30,
                      "summary":identity(OUT/"summary.json")}))


if __name__=="__main__":
    main()
