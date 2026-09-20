"""Receive final bounded chapter UI evidence; never run a lab, browser or model."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def identity(name):
    data = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(data), "sha256": sha256(data).hexdigest()}


def verify(item):
    actual = identity(item.get("path", item.get("local_path")))
    assert actual["bytes"] == item["bytes"] and actual["sha256"] == item["sha256"], actual
    return actual


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def save(name, value):
    (ROOT / name).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def edit(name, old, new):
    path = ROOT / name
    data = path.read_bytes()
    newline = "\r\n" if data.count(b"\r\n") == data.count(b"\n") else "\n"
    content = data.decode("utf-8").replace("\r\n", "\n")
    assert old in content, (name, old)
    path.write_bytes(content.replace(old, new, 1).replace("\n", newline).encode("utf-8"))


ui = read("research/inference-benchmark-browser.json")
assert ui["verdict"]["bounded_ui_passed_after_fixes"] is True
assert ui["verdict"]["browser_closed"] is True
formal = verify(ui["source"])
assert formal["sha256"] == "a11b78e98079294efa665966e28f39c3024df213cb813381c8c685681954b487"
shots = [verify(item) for item in ui["screenshots"]]
static = read("research/inference-benchmark-static-mobile-final.json")
assert static["allPassed"] and static["rows"][0]["sha256"] == formal["sha256"]
for item in read("research/inference-benchmark-lab-test.json")["inputs"]:
    verify(item)
name = "research/inference-benchmark-integration.json"
report = read(name)
assert "browser_acceptance" not in report
report["before_mobile_formal_identity"] = report["formal"]
report["formal"] = formal
report["formal_only_changes"].append("Split the p95 worked formula across two aligned lines after actual 390px viewport overflow; mathematical content and 78-formula count unchanged.")
report["static_final"] = identity("research/inference-benchmark-static-mobile-final.json")
report["site_fix"] = {
    "reason": "The browser requested undeclared /favicon.ico and received 404. Added an original book SVG and a rel=icon URL with the repository base path.",
    "files": [identity("docs/.vitepress/config.mjs"), identity("docs/public/favicon.svg")],
    "scope": "Global head/icon only; no text, lab or navigation behavior change."
}
report["builds"] += [
    {"seconds": 41.62, "status": "passed mobile formula fix"},
    {"seconds": 41.97, "status": "passed icon declaration; only pre-existing large chunk notice"}
]
report["preview_history"] = [report["preview"], {"port": 4291, "pid": 61236, "http_status": 200}]
report["preview"] = {"port": 4292, "pid": 65648, "http_status": 200, "icon_http_status": 200,
    "scope": "Fresh hidden static preview; each prior owned process command identity checked before stopping."}
report["browser_acceptance"] = {
    "received_utc": datetime.now(timezone.utc).isoformat(),
    "status": "passed bounded chapter UI after documented fixes",
    "events": identity("research/inference-benchmark-browser.json"),
    "review": identity("research/inference-benchmark-browser-review.md"),
    "screenshots_verified": shots,
    "root_actually_viewed": ["narrow-p95-overflow", "narrow-code", "narrow-p95-final", "desktop-final", "narrow-table", "search"],
    "root_observation": "Observed the original clipped p95 line, then its complete two-line repair; desktop text/sidebar/TOC readable, horizontally scrolled table/code usable, full-title search result visible.",
    "scope": "390x844 and 1440x1000; answers, keyboard scrolling, copy feedback, 1310 pager, full-title search and final icon loading. No real model/service/benchmark; no whole-book acceptance.",
    "browser_session_closed": True
}
report["status"] = "1311 content, offline lab, static, build and bounded UI acceptance received. Whole edition remains incomplete and private."
save(name, report)

edit("research/inference-writing-progress.md", "前十章已接入正式正文并完成局部内容与网站验收。整编及整书仍在制作。", "十一章已接入正式正文并完成局部内容与网站验收。本编逐章检查已完成，整书仍在制作，后续仍需全书统一复核。")
edit("research/inference-writing-progress.md", "十章位于docs/zh-cn/course/13-inference-deployment。知识先修、related与正文跨链已接好，当前目录198篇文章+7导航。", "十一章位于docs/zh-cn/course/13-inference-deployment。知识先修、related与正文跨链已接好，当前目录199篇文章+7导航。")
service_row = next(line for line in (ROOT / "research/inference-writing-progress.md").read_text(encoding="utf-8").splitlines() if line.startswith("| 1310模型服务 |"))
edit("research/inference-writing-progress.md", service_row, service_row + "\n| 1311同负载评测 | 完整12节、6答案、78公式；质量/时钟/失败/资源与固定工具口径，Lab81一次八项离线检查；独立审校、最终构建和两宽局部网页验收通过 |")
edit("research/inference-writing-progress.md", "后续继续1311同请求的质量/速度/资源比较。", "1311同请求质量/速度/资源比较已完成局部验收：正式57,789 B，最终构建41.97秒；手机p95长公式和缺图标问题已修复并复查。Lab81八项离线检查仅执行一次，全部通过0.434秒，不产生模型性能。正文/代码/审校已push3f500ec，本批继续备份网页记录。后续接第十四编任务评测设计与有限原始资料，详见evaluation-progress.md。")
edit("research/PROJECT.md", "第十三编1301–1310已有正文", "第十三编1301–1311已有正文")
edit("research/PROJECT.md", "1311服务评测继续制作，固定版本benchmark有限入口见 `reading/inference-benchmark-intake.md`，没有性能成绩。当前198篇文章加7导航", "1311服务评测正文、Lab81唯一八项离线检查、静态/构建及手机/桌面局部验收已完成；固定工具口径与失败分母分别说明，没有真实性能成绩。正文和实验已push3f500ec，网页记录继续分批同步。第十四编任务评测进入设计和原始资料阶段，见evaluation-progress.md。当前199篇文章加7导航")
progress = ROOT / "research/inference-benchmark-progress.md"
progress.write_bytes(progress.read_bytes() + "\n## 局部验收接收\n\n3f500ec已备份正式正文、冻结Lab81、唯一八项离线检查及独立审查。网页检查发现并修正一条p95长公式及全局未声明图标的404；原始失败保留，最终57,789 B、78公式、6答案，最终构建41.97秒。手机与桌面限定交互通过，root接收最终报告和截图身份，并实际看了原超宽式、修复后式、代码、表格、桌面和搜索六图。浏览器已关闭，4292本地预览保留。工具有一次snapshot结果未能落盘的写文件错误，报告按真实范围单列，不伪造输出；其后最终页面状态与资源核查完成。Labs1–81不重跑，无真实模型速度或显存测量。第十三编逐章局部验收完成，整书与公开验收仍未完成。\n".encode("utf-8"))
print(json.dumps({"formal": formal, "screenshots_verified": len(shots), "status": report["status"]}, ensure_ascii=False))
