"""Author checks: prose examples, CLI reproducibility, saved evidence and boundaries."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/53-low-rank-adaptation"
READING=ROOT/"research/reading"

def run(args,cwd):
    return subprocess.run([sys.executable,"-X","utf8",*map(str,args)],cwd=cwd,capture_output=True,text=True,encoding="utf-8",check=True)

def validate():
    expected=json.loads((LAB/"outputs/cpu-formal/report.json").read_text(encoding="utf-8"))
    blocks=[];containers=0
    with tempfile.TemporaryDirectory(prefix="lab53-author-") as tmp:
        temp=Path(tmp)
        for name in ("lora-low-rank-updates","qlora-quantized-base"):
            path=READING/"adaptation-drafts"/(name+".md")
            source=path.read_text(encoding="utf-8")
            n=source.count("<details>")
            assert n==source.count("</details>")==6;containers+=n
            for index,code in enumerate(re.findall(r"```python\s*\n(.*?)\n```",source,re.S),1):
                script=temp/f"{name}-{index}.py";script.write_text(code,encoding="utf-8")
                output=run([script],temp)
                blocks.append({"page":name,"block":index,"stdout":output.stdout.strip()})
        initial=set(temp.iterdir())
        default=json.loads(run([LAB/"adaptation.py"],temp).stdout)
        assert default==expected
        assert set(temp.iterdir())==initial
        dest=temp/"new-run"
        run([LAB/"adaptation.py","--output-dir",dest],temp)
        saved=dest/"report.json";assert json.loads(saved.read_text(encoding="utf-8"))==expected
        before=hashlib.sha256(saved.read_bytes()).hexdigest()
        denied=subprocess.run([sys.executable,"-X","utf8",str(LAB/"adaptation.py"),"--output-dir",str(dest)],
                              cwd=temp,capture_output=True,text=True,encoding="utf-8")
        assert denied.returncode==2 and "already exists" in denied.stderr
        assert before==hashlib.sha256(saved.read_bytes()).hexdigest()
        independent=json.loads(run([LAB/"verify_saved.py","--report",saved],temp).stdout)
        checks=json.loads(run([LAB/"check_examples.py"],temp).stdout)
    return {"status":"passed","date":"2026-09-20","python_blocks":blocks,
            "details_containers":containers,"answer_correctness":"container count is structural only; mathematical answers separately author-reviewed",
            "outside_cwd":{"default_stdout_equals_formal":True,"default_writes_nothing":True,"new_saved_equals_formal":True,
                           "refuses_existing_directory":True,"prior_report_unchanged":True},
            "independent_verifier":independent,"behavior_checks":checks}

if __name__=="__main__":
    print(json.dumps(validate(),ensure_ascii=False,indent=2))
