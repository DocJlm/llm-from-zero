"""Acquire selected official DPO implementation files at the resolved fixed HEAD."""
import hashlib,json,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPO="eric-mitchell/direct-preference-optimization"
COMMIT="f8b8c0f49dc92a430bae41585f9d467d3618fe2f"
DEST=ROOT/".references/preference-primary/direct-preference-optimization"
FILES=["README.md","LICENSE","requirements.txt","train.py","trainers.py","preference_datasets.py","utils.py",
       "config/config.yaml","config/loss/dpo.yaml","config/loss/sft.yaml","config/loss/ipo.yaml",
       "config/model/blank_model.yaml","config/model/pythia28.yaml","config/model/pythia69.yaml"]
records=[];unavailable=[]
for name in FILES:
    url=f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/{name}"
    path=DEST/name;path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        payload=path.read_bytes()
    else:
        request=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 research-reading"})
        try:payload=urllib.request.urlopen(request,timeout=40).read()
        except urllib.error.HTTPError as error:
            unavailable.append({"upstream_path":name,"url":url,"http_status":error.code});continue
        with path.open("xb") as out:out.write(payload)
    records.append({"path":path.relative_to(ROOT).as_posix(),"upstream_path":name,"url":url,
                    "bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest(),"status":"acquired_not_read"})
manifest=ROOT/"research/manifests/preference-primary-code.json"
with manifest.open("x",encoding="utf-8") as out:json.dump({"date":"2026-09-20","repository":REPO,"commit":COMMIT,
     "commit_resolution":"git ls-remote HEAD","scope":"selected source/config files; not whole repository","files":records,"unavailable":unavailable},out,ensure_ascii=False,indent=2)
print(json.dumps({"files":len(records),"commit":COMMIT,"manifest":manifest.relative_to(ROOT).as_posix()}))
