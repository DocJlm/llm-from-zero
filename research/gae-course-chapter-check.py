"""Execute every complete Python block and check candidate tables against saved data."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
CHAPTER=ROOT/"research/reading/gae-course-1103.md"
REPORT=ROOT/"labs/59-advantage-estimators/outputs/cpu-formal-v2/report.json"


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    raw=CHAPTER.read_bytes();text=raw.decode("utf-8");saved=json.loads(REPORT.read_text(encoding="utf-8"))
    snippets=re.findall(r"```python\n(.*?)```",text,re.S)
    if len(snippets)!=2:raise AssertionError("Complete Python block inventory")
    rows=[]
    for i,code in enumerate(snippets,1):
        result=subprocess.run([sys.executable,"-B","-X","utf8","-c",code],cwd=ROOT,text=True,encoding="utf-8",capture_output=True,timeout=30)
        rows.append({"number":i,"code_sha256":sha(code.encode()),"exit_code":result.returncode,"stdout":result.stdout,"stderr":result.stderr})
        if result.returncode:raise AssertionError(rows[-1])
    checks=[]
    names={"exact":"真价值","common-child-error":"共同后继误差","asymmetric-error":"非对称后继误差"}
    for row in saved["results"]["tree"]:
        if row["gamma"]!="9/10":continue
        lam={"0":"0","4/5":"0.8","1":"1"}[row["lambda"]]
        expected=f'| {names[row["critic"]]} | {lam} | {row["mean_start_discounted"][0]:.6f} | {row["root_variance"]:.6f} |'
        if expected not in text:raise AssertionError("Table mismatch: "+expected)
        checks.append("saved-table-"+row["critic"]+"-"+lam)
    for row in saved["results"]["baseline"]["rows"]:
        if row["variance"] not in text:raise AssertionError("Missing exact baseline variance")
        checks.append("exact-baseline-variance-"+row["baseline"])
    if text.count("<summary>展开解答</summary>")!=6:raise AssertionError("Six detailed answers")
    checks.append("six-detailed-answer-blocks")
    if "cpu-formal-v1\n```" in text:raise AssertionError("Wrong saved run command")
    checks.append("saved-command-targets-passing-v2")
    for target in ["labs/59-advantage-estimators/run_lab.py","labs/59-advantage-estimators/verify_saved.py"]:
        done=subprocess.run([sys.executable,"-B","-X","utf8",target,"--help"],cwd=ROOT,text=True,encoding="utf-8",capture_output=True,timeout=30)
        if done.returncode:raise AssertionError(done.stderr)
        checks.append("cli-help-"+Path(target).name)
    result={"status":"passed","created_utc":datetime.now(timezone.utc).isoformat(),"chapter_sha256":sha(raw),"report_sha256":sha(REPORT.read_bytes()),"snippets":rows,"check_count":len(checks),"checks":checks,"scope":"Two complete Python blocks in fresh processes, saved numerical table transfer and CLI help; no new experiment choices or optimizer steps."}
    with args.output.open("x",encoding="utf-8",newline="\n") as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":main()
