"""Receive bounded UI evidence; preserve the unresolved search-load observation."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((root / name).read_text(encoding="utf-8"))


def identity(name):
    data = (root / name).read_bytes()
    return {"path": name, "bytes": len(data), "sha256": sha256(data).hexdigest()}


def verify(item):
    actual = identity(item["path"])
    assert actual["bytes"] == item["bytes"] and actual["sha256"] == item["sha256"], actual
    return actual


event_path = "research/evaluation-task-browser.json"
review_path = "research/evaluation-task-browser-review.md"
assert identity(event_path)["sha256"] == "dd7bce818f5696f0949166f75d2a51773950521ba99f91c0740367541fa85fa4"
assert identity(review_path)["sha256"] == "4bc3545567e427bceaf629e0c012e6b5d086267e08d70902d0bacb1cd750e926"
ui = read(event_path)
assert ui["browser_closed"] is True
sources = [verify(item) for item in ui["source_identity"]]
shots = [verify(item) for item in ui["screenshots"]]
assert len(shots) == 9 and len(ui["events"]) == 68
record_name = "research/evaluation-task-integration.json"
record = read(record_name)
assert "browser_acceptance" not in record
assert record["formal"] == sources[0]
assert record["previous_chapter"]["after"] == sources[1]
assert record["static"]["allPassed"]
record["browser_acceptance"] = {
    "received_utc": datetime.now(timezone.utc).isoformat(),
    "status": "Assigned local reading and interaction checks passed; first-search performance remains an explicit follow-up, not a passed performance target.",
    "events": identity(event_path), "review": identity(review_path),
    "screenshots_verified": shots,
    "root_actually_viewed": ["startup", "narrow-code", "narrow-formula", "narrow-table", "desktop-top", "1311-q01", "1311-q01-final", "search-final"],
    "root_observations": "Read the complete review; inspected final resource data and source/screenshot metadata. Viewed the readable desktop and narrow layouts, complete aligned formulas, scrolled code/table, initial misplaced 1311 screenshot, actual corrected Q01 text, and final title search results.",
    "browser_closed": True,
    "preserved_observations": ["Initial Q01 locator matched no paragraph; first screenshot is the chapter top. Corrected explicit-text locator and a second screenshot show the clarification.", "Initial full-text search had no results while its index loaded; later exact-title results and a real click succeeded."],
    "search_followup": {"resource_duration_ms": 16659.09999999404, "http_status": 200,
        "built_file": "docs/.vitepress/dist/assets/chunks/@localSearchIndexroot.NmfLVuZ0.js",
        "built_bytes_observed_by_root": 15443814,
        "scope": "One browser resource entry from this local preview, not a general latency benchmark or proof of network/CPU cause. Index size diagnosis is assigned separately."},
}
record["status"] = "1401 content/manual-pack/static/build and bounded local UI acceptance received. Search first-load optimization, later chapters and whole-edition/public acceptance remain unfinished; repository private."
(root / record_name).write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

project = root / "research/PROJECT.md"
data = project.read_bytes()
old = "第十四编任务评测进入设计和原始资料阶段，见evaluation-progress.md。当前199篇文章加7导航".encode("utf-8")
new = "第十四编1401完整八节、六练习与人工Lab82题包已接入，来源/正文/任务包审阅、严格公式、构建和两宽局部交互检查完成；首次搜索索引资源加载约16.66秒的观察保留，性能优化尚待处理。1402已完成复用旧报告的接续设计，Paloma限定方法范围尚待读，见evaluation-progress.md。当前200篇文章加7导航".encode("utf-8")
assert data.count(old) == 1
project.write_bytes(data.replace(old, new, 1))
progress = root / "research/evaluation-progress.md"
progress.write_bytes(progress.read_bytes() + "\n## 1401局部页面验收接收\n\nd4e40bd已push1402设计。1401在390×844与1440×1000的阅读/公式、六答案、全部实际超宽表与代码的键盘横滚、复制反馈、1311往返及完整标题搜索实点通过；9截图和68事件保存，专属浏览器关闭。root全文读报告、核两正文与9图身份，并实际看8图。首次Q01定位图只显示首屏，正确定位后另图可见新说明，两份证据均保留。\n\n搜索首次加载存在约16.66秒资源等待，加载后检索和点击正常；38项实际浏览器资源均200，console/errors空。这仅是本次本地资源记录，不是全站性能通过。root查得索引产物15,443,814 B，已单独安排只读体积诊断；来源于网络还是解析/其他环节尚未确定，不作推断。后续需处理首次检索等待，并继续1402有限来源与正文。当前整书、整站性能及公开验收仍未完成。\n".encode("utf-8"))
print(json.dumps({"sources_verified": len(sources), "screenshots_verified": len(shots), "status": record["status"]}, ensure_ascii=False))
