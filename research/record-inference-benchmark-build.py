"""Record the two observed builds and the fresh owned preview, without running either."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


path = ROOT / "research/inference-benchmark-integration.json"
report = json.loads(path.read_text(encoding="utf-8"))
assert "builds" not in report
formal = identity("docs/zh-cn/course/13-inference-deployment/benchmark.md")
static = json.loads((ROOT / "research/inference-benchmark-static-final.json").read_text(encoding="utf-8"))
assert static["allPassed"] and static["rows"][0]["sha256"] == formal["sha256"]
test = json.loads((ROOT / "research/inference-benchmark-lab-test.json").read_text(encoding="utf-8"))
for item in test["inputs"]:
    assert identity(item["path"]) == item
report["initial_formal_identity"] = report["formal"]
report["formal"] = formal
report["formal_only_changes"].append("Exercise 3: name the intersection of protocol completion and quality pass explicitly in question and answer; no numbers, formulas or lab code changed. Independent interface review closed this correction.")
report["interface_review"] = identity("research/reading/inference-benchmark-course-interface-review.md")
report["static_final"] = identity("research/inference-benchmark-static-final.json")
report["builds"] = [
    {"seconds": 40.93, "status": "passed initial integration; final exercise wording was clarified during this build, so this build is not the final accepted identity"},
    {"seconds": 40.22, "status": "passed final 57754-byte article; only the pre-existing large chunk notice"},
]
report["catalog"] = {"articles": 199, "navigation_pages": 7}
report["preview"] = {"port": 4290, "pid": 65024, "http_status": 200,
    "scope": "Owned 4289 PID66380 command identity checked before stopping; new hidden VitePress static preview after final build."}
report["status"] = "Final local static and build checks passed; bounded browser acceptance in progress."
report["build_recorded_utc"] = datetime.now(timezone.utc).isoformat()
path.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
progress = ROOT / "research/inference-benchmark-progress.md"
progress.write_bytes(progress.read_bytes() + "\n正式页练习3已按独立复核明确统计协议完成与质量通过的交集，候选保持原身份；最终57,754 B、78公式、6答案和先修/本地链接静态通过。最终构建40.22秒通过，目录199文章+7导航；新4290本地预览HTTP200。手机/桌面网页验收进行中；此时保存通过的代码、正文与来源记录，不等网页或整书全部完成才push。\n".encode("utf-8"))
print(json.dumps({"formal": formal, "status": report["status"]}, ensure_ascii=False))
