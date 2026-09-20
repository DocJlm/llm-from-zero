"""Check the complete default CLI from an isolated non-root working directory."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/55-dpo"
SAVED=LAB/"outputs/cpu-formal-identity-v2/report.json"


def run():
    expected=json.loads(SAVED.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="dpo-lab-cli-",dir=ROOT/"research/reading") as directory:
        cwd=Path(directory).resolve()
        assert cwd.is_relative_to((ROOT/"research/reading").resolve())
        before=list(cwd.iterdir())
        result=subprocess.run([sys.executable,"-X","utf8",str(LAB/"dpo.py")],cwd=cwd,capture_output=True,text=True,encoding="utf-8",check=True)
        actual=json.loads(result.stdout)
        assert list(cwd.iterdir())==before
        for key in ("identity","fixture","initial","before","after","parameters","microbatches","dependencies","beta_probe","finite_examples","length_mean_alternative","reference_free_alternative"):
            assert actual[key]==expected[key],key
        a=actual["oracle"]["parameter_differences"];e=expected["oracle"]["parameter_differences"]
        assert a["coordinates"]==e["coordinates"]==840 and len(a["per_tensor"])==17
        for name in a["per_tensor"]:
            for key in ("coordinates","max_absolute_error","worst_coordinate","finite_differences"):
                assert a["per_tensor"][name][key]==e["per_tensor"][name][key],(name,key)
        assert actual["oracle"]["logit_gradient_max_error"]==expected["oracle"]["logit_gradient_max_error"]
        assert actual["restoration"]["disk"]=="not_requested"
        progress=result.stderr.strip().splitlines()
        assert len(progress)==17
    return {"status":"passed","default_full_840_differences":True,"all_17_tensor_progress_records":progress,
            "all_non_timing_model_and_gradient_values_equal_formal":True,"default_added_no_cwd_files":True,
            "disk_checkpoint_write_not_requested":True,"report_sha256":hashlib.sha256(SAVED.read_bytes()).hexdigest(),
            "scope":"Independent temporary cwd inside assigned research tree; runtime import caches are not experiment output files."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--output",type=Path);args=parser.parse_args()
    result=run();payload=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    if args.output:
        with args.output.open("x",encoding="utf-8",newline="\n") as handle:handle.write(payload)
    print(payload,end="")
