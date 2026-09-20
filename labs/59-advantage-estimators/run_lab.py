"""Run the fixed finite experiment once; refuse to overwrite any output."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
import traceback
import torch
import mechanisms
import checks

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE_NAMES=["fixture.json","mechanisms.py","oracle.py","checks.py","run_lab.py"]
DESIGN=ROOT/"research/reading/gae-course-lab59-design.md"
APPROVAL=ROOT/"research/reading/gae-course-lab59-approval.md"


def identity(path):
    b=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def main():
    p=argparse.ArgumentParser();p.add_argument("--output-dir",type=Path,required=True);args=p.parse_args()
    output=args.output_dir.resolve()
    output.mkdir(parents=True,exist_ok=False)
    start=datetime.now(timezone.utc).isoformat()
    fixture=json.loads((HERE/"fixture.json").read_text(encoding="utf-8"))
    source=[identity(HERE/name) for name in SOURCE_NAMES]
    provenance={"design":identity(DESIGN),"approval":identity(APPROVAL)}
    if provenance["design"]["sha256"]!="a1563074992b374039df8ba6964ed5a167d4557e6433be2fc081c7125a8208d2": raise ValueError("Fixed design changed")
    context={"started_utc":start,"command":sys.argv,"python":platform.python_version(),"torch":torch.__version__,"device":"cpu","dtype":"float64","threads":1,"sources":source,"provenance":provenance,"fixture":fixture}
    data=None
    try:
        data=mechanisms.compute(fixture)
        checked=checks.check(data)
        report={"schema":"advantage-estimators-report-v1","status":"passed",**context,"finished_utc":datetime.now(timezone.utc).isoformat(),"results":data,"verification":checked,"limits":["Finite mechanism experiment, no language model, environment or random sampling.","0 SGD, 0 critic fit; three backward calls total including two shared probes.","Known mathematics and existing Lab58 trajectories; not a blind performance test."]}
        target=output/"report.json"
        with target.open("x",encoding="utf-8",newline="\n") as f: json.dump(report,f,ensure_ascii=False,indent=2);f.write("\n")
        print(json.dumps({"status":"passed","report":str(target),"sha256":identity(target)["sha256"],**checked},ensure_ascii=False))
    except Exception:
        failure={"status":"failed",**context,"failed_utc":datetime.now(timezone.utc).isoformat(),"partial_results":data,"traceback":traceback.format_exc()}
        with (output/"failure.json").open("x",encoding="utf-8",newline="\n") as f: json.dump(failure,f,ensure_ascii=False,indent=2);f.write("\n")
        raise


if __name__=="__main__": main()
