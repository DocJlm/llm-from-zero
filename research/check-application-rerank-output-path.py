"""Check the report path fix and preparation entry point without model forward."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/"labs/90-fusion-reranking/retrieval.py"
spec=importlib.util.spec_from_file_location("lab90_paths",path)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
rows=[]
with tempfile.TemporaryDirectory(prefix="lab90-report-path-") as folder:
    base=Path(folder)
    target=base/"x.txt"
    target.write_bytes(b"path identity\n")
    absolute=module.file_identity(target,relative_to=base)
    previous=Path.cwd()
    try:
        os.chdir(base)
        relative=module.file_identity(Path("x.txt"),relative_to=Path("."))
    finally:
        os.chdir(previous)
    assert absolute==relative=={"path":"x.txt","bytes":14,"sha256":hashlib.sha256(b"path identity\n").hexdigest()}
    rows=[absolute,relative]
command=[str(ROOT/".venv/Scripts/python.exe"),"-X","utf8","-B","labs/90-fusion-reranking/prepare_model.py","--check-only"]
completed=subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding="utf-8")
assert completed.returncode==0,completed.stderr
prepared=json.loads(completed.stdout)
assert len(prepared["files"])==6 and all(r["action"]=="verified_existing" for r in prepared["files"])
report={"date":"2026-10-06","status":"report_paths_and_offline_preparation_passed","source_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
        "tested_previous_core_sha256":hashlib.sha256((ROOT/"research/results/application-rerank-tested-source-v1.py").read_bytes()).hexdigest(),
        "path_results":rows,"preparation_command":command,"preparation":prepared,
        "prepare_source_sha256":hashlib.sha256((ROOT/"labs/90-fusion-reranking/prepare_model.py").read_bytes()).hexdigest(),
        "scope":"Only report-relative path correction after successful tests; actual CLI will exercise final source. Existing six model files verified, no redownload or model forward."}
with (ROOT/"research/application-rerank-output-path-check.json").open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(report,stream,ensure_ascii=False,indent=2);stream.write("\n")
print(json.dumps({"status":report["status"],"files":len(prepared["files"])},ensure_ascii=False))
