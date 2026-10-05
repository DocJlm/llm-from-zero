"""Select existing actual Lab88 objects; separately evaluate authored arithmetic for exposition."""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "labs/88-lexical-retrieval/results/reference-v1"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity(path):
    raw = path.read_bytes()
    return {"path":path.relative_to(ROOT).as_posix(),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}


report = read(BASE/"report.json")
files = {row["path"]:row for row in report["artifacts"]}
selected = ["toy/main/response.json","toy/main/view.json","lab87/S3-learner/view.json","lab87/S3-learner/response.json"]
for path in selected:
    actual = identity(BASE/path)
    assert actual["bytes"] == files[path]["bytes"] and actual["sha256"] == files[path]["sha256"]
main = read(BASE/selected[0])
view = read(BASE/selected[1])
s3 = read(BASE/selected[3])
s3_view = read(BASE/selected[2])
result = {
    "date":"2026-10-05","scope":"Existing exact CLI objects and explicitly separate authored formula calculations; no Lab rerun.",
    "source_report":identity(BASE/"report.json"),"selected_sources":[identity(BASE/path) for path in selected],
    "main_request":main["request"],"main_d1_complete":main["ranked"][0],
    "main_scoring":view["descriptor"]["scoring"],
    "main_score_table":[[row["doc_id"],*(f'{c["contribution"]:.6f}' for c in row["contributions"]),f'{row["score"]:.6f}']
                        for row in main["ranked"]],
    "s3_score_table":[[row["provenance"]["body"]["source"]["doc_id"],str(row["length"]),
                       str(row["contributions"][0]["tf"]),f'{row["score"]:.6f}'] for row in s3["ranked"]],
    "s3_statistics":{key:s3_view["statistics"][key] for key in ["N","total_length","average_length"]},
    "authored_idf_comparison":[{"N":4,"df":df,"classic":math.log(4/df),
                                "positive":math.log1p((4-df+0.5)/(df+0.5)),
                                "rsj":math.log((4-df+0.5)/(df+0.5))} for df in [1,2,3,4]],
    "authored_exercise3_arithmetic":{"idf":math.log(8/5),"scores":{"A":math.log(8/5)*11/8,
                                                              "B":math.log(8/5)*2,"C":math.log(8/5)},
                                     "order":["B","A","C"],"scope":"Hand-derived fractions evaluated, not an added Lab88 run"},
}
assert result["main_d1_complete"]["doc_id"] == "D1"
target = ROOT/"research/reading/application-sparse-chapter-evidence.json"
with target.open("xb") as stream:
    stream.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({key:result[key] for key in ["main_score_table","s3_score_table","authored_idf_comparison",
                                            "authored_exercise3_arithmetic"]},ensure_ascii=False,indent=2))
