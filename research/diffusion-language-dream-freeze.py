"""Freeze Dream bounded research, preserving acquired-not-read acquisition manifests."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
READING=ROOT/"research/reading"
OUT=READING/"diffusion-language-dream-freeze.json"
assert not OUT.exists()
def identity(path):
    raw=path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
ledger=json.loads((READING/"diffusion-language-dream-ledger.json").read_text(encoding="utf8"))
assert len(ledger["pages"])==17 and len(ledger["source_files"])==17
source_entries=[ledger["paper_pdf"],*ledger["source_files"]]
for row in ledger["pages"]:
    source_entries.extend([row["text"],row["image"]])
for old in source_entries:
    got=identity(ROOT/old["path"])
    assert got["sha256"]==old["sha256"] and got["bytes"]==old["bytes"],old["path"]
hf=json.loads((READING/"diffusion-language-dream-hf-acquisition.json").read_text(encoding="utf8"))
metadata=ROOT/".references/diffusion-language/hf-dream"/hf["revision"]/"api-metadata.json"
assert identity(metadata)["sha256"]==hf["metadata_sha256"]
source_entries.append(identity(metadata))
checks=json.loads((READING/"diffusion-language-dream-checks.json").read_text(encoding="utf8"))
assert checks["status"]=="passed"
assert checks["parameter_account"]["config_sha256"]==next(s["sha256"] for s in ledger["source_files"] if s["path"].endswith("/config.json"))
artifacts=sorted([*READING.glob("diffusion-language-dream-*"),*(ROOT/"research").glob("diffusion-language-dream-*")])
artifacts=[p for p in artifacts if p.is_file() and p!=OUT]
result={"date":"2026-09-20","status":"research_complete_not_chapter_or_lab_complete",
        "paper_pages_read":17,"selected_source_files_read":17,"math_checks":"passed original standard-library reconstructions only",
        "sources":[identity(ROOT/s["path"]) for s in source_entries],
        "inherited_acquisition_manifest":identity(ROOT/"research/manifests/diffusion-language-acquisition.json"),
        "artifacts":[identity(p) for p in artifacts],
        "limits":"No weights, remote-code execution, model inference/training, GPU benchmarks, book integration or deployment. Sources under .references are not to be committed."}
with OUT.open("x",encoding="utf8") as f:
    json.dump(result,f,ensure_ascii=False,indent=2)
    f.write("\n")
print(json.dumps({"source_files":len(source_entries),"artifacts":len(artifacts),"freeze":identity(OUT)},ensure_ascii=False,indent=2))
