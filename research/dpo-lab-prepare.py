"""Freeze approved input values and source identities before running Lab55."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PLAN=ROOT/"research/reading/dpo-design-freeze.json"
frozen=json.loads(PLAN.read_text(encoding="utf-8"))
for row in frozen["files"]:
    assert hashlib.sha256((ROOT/row["path"]).read_bytes()).hexdigest()==row["sha256"]
HERE=ROOT/"labs/55-dpo"
HERE.mkdir(parents=True,exist_ok=False)
fixture_source=ROOT/"research/reading/dpo-design-fixture.json"
fixture=json.loads(fixture_source.read_text(encoding="utf-8"))
fixture["status"]="fixed_input_fixture_from_approved_design"
fixture["design_fixture_sha256"]=hashlib.sha256(fixture_source.read_bytes()).hexdigest()
with (HERE/"fixture.json").open("x",encoding="utf-8",newline="\n") as handle:
    json.dump(fixture,handle,ensure_ascii=False,indent=2);handle.write("\n")
source_names=["labs/28-transformer-block/decoder.py","research/reading/dpo-design-freeze.json",
              "research/reading/preference-primary-freeze.json","research/manifests/preference-primary-dpo-v3.json",
              "research/manifests/preference-primary-code.json"]
record={"date":"2026-09-20","status":"source_and_input_frozen_before_lab_execution",
        "source_files":[{"path":name,"sha256":hashlib.sha256((ROOT/name).read_bytes()).hexdigest()} for name in source_names],
        "primary_paper":{"url":"https://arxiv.org/abs/2305.18290v3","version":"v3 2024-07-29","scope":"previous full 27-page reading with all figures and tables"},
        "official_code":{"repository":"eric-mitchell/direct-preference-optimization","commit":"f8b8c0f49dc92a430bae41585f9d467d3618fe2f","scope":"previous selected 13-file reading; no import of upstream training code"},
        "implementation":"Original DPO arithmetic and scalar decoder oracle, using this project's immutable Lab28 model class. No external weights/data."}
with (HERE/"sources.json").open("x",encoding="utf-8",newline="\n") as handle:
    json.dump(record,handle,ensure_ascii=False,indent=2);handle.write("\n")
print("Prepared fixed fixture and sources; no model instantiated.")
