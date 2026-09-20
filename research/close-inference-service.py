"""Receive finite source/UI records; no lab, model, build or network execution."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json

ROOT = Path(__file__).resolve().parent.parent


def identity(path):
    body = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(body), "sha256": sha256(body).hexdigest()}


def verify(record):
    path = record.get("path", record.get("local_path"))
    actual = identity(path)
    assert actual["bytes"] == record["bytes"], path
    assert actual["sha256"] == record["sha256"], path
    return actual


def save(path, value):
    (ROOT / path).write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def edit(path, old, new):
    p = ROOT / path
    raw = p.read_bytes()
    newline = "\r\n" if raw.count(b"\r\n") == raw.count(b"\n") else "\n"
    text = raw.decode().replace("\r\n", "\n")
    assert old in text, path
    p.write_bytes(text.replace(old, new, 1).replace("\n", newline).encode())


manifest = json.loads((ROOT / "research/manifests/inference-benchmark-intake.json").read_text(encoding="utf-8"))
received = [verify(row) for row in manifest["source_identities"] + manifest["artifacts"]]
assert len(received) == 15
save("research/inference-benchmark-intake-acceptance.json", {
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "manifest": identity("research/manifests/inference-benchmark-intake.json"),
    "records_verified": received,
    "root_reading": "Root read the complete Chinese intake note in bounded sections; one aggregate output truncated, then final section read separately. Root did not reread all upstream files. Reader-specific scope remains in ledger.",
    "next_design": "Own system+user messages and strict Lab80 terminal rules for the main experiment design; fixed vLLM bench only as a separately defined tool comparison.",
    "execution": "Hash and JSON reception only; no benchmark, tokenizer, model or service execution."
})

ui = json.loads((ROOT / "research/inference-service-browser.json").read_text(encoding="utf-8"))
verify(ui["source"])
shots = [verify(s) for s in ui["screenshots"]]
assert ui["verdict"]["bounded_ui_passed"] is True
integration_path = "research/inference-service-integration.json"
integration = json.loads((ROOT / integration_path).read_text(encoding="utf-8"))
integration["browser_acceptance"] = {
    "status": "passed bounded chapter UI",
    "received_utc": datetime.now(timezone.utc).isoformat(),
    "review": identity("research/inference-service-browser-review.md"),
    "events": identity("research/inference-service-browser.json"),
    "screenshots_verified": shots,
    "root_actually_viewed": ["startup (previous context)", "desktop-top", "narrow-formula", "narrow-table", "search-results"],
    "root_observation": "Desktop article/sidebar/TOC readable; two-line memory formula within mobile viewport; table wraps inside body; search title result visible. No body change required.",
    "scope": "390x844 and 1440x1000, answer clicks, copy feedback, 1309 pager and full-title search. Not an all-book acceptance, model deployment or benchmark.",
    "browser_session_closed": True
}
save(integration_path, integration)

edit("research/inference-service-progress.md",
     "手机/桌面限定网页验收进行中，尚未把build成功记成UI通过。",
     "手机390×844与桌面1440×1000限定网页验收已通过：9公式、6答案、16代码块、9表格，实际复制反馈、1309下一节与完整标题搜索均正常。50条事件、8张截图保存；root全文接收review并查看桌面、窄屏公式、表格及搜索四图，前序还看过startup。第一次搜索尚无结果和details快照空范围均保留，没有抹去中间状态。浏览器已关闭，4289本地预览保留。网页通过不代表GPU服务实际运行。")
edit("research/inference-service-progress.md",
     "72e1ed0已同步全部固定来源、审后候选、客户端唯一测试与双章审。本批再同步正式正文、导航及构建/语法记录；网页验收将单批备份。",
     "72e1ed0已同步全部固定来源、审后候选、客户端唯一测试与双章审；5306ef3已同步正式正文、导航及构建/语法记录。本批接收网页验收并继续私有备份。1311固定benchmark有限入口也已落盘：8份新源码中4份短文件全文、4份采用范围，另复用2份旧源码及2份本地记录；root全文接收中文notes、核对15项来源/产物身份，没有冒称全文重读所有原件。下一步写同请求质量/速度/资源的课程和有界设计；整书goal仍active。")

edit("research/inference-writing-progress.md", "前九章已接入正式正文", "前十章已接入正式正文")
edit("research/inference-writing-progress.md",
     "九章位于docs/zh-cn/course/13-inference-deployment。知识先修、related与正文跨链已接好，当前目录197篇文章+7导航。",
     "十章位于docs/zh-cn/course/13-inference-deployment。知识先修、related与正文跨链已接好，当前目录198篇文章+7导航。")
edit("research/inference-writing-progress.md",
     "| 1309本地部署 | 完整12节、6答案、15公式；固定llama.cpp构建/CLI/GGUF与Qwen产物来源，完整下载、CPU/GPU及转换设计；Lab79唯一小文件校验测试、双审、构建与两宽局部网页验收通过 |",
     "| 1309本地部署 | 完整12节、6答案、15公式；固定llama.cpp构建/CLI/GGUF与Qwen产物来源，完整下载、CPU/GPU及转换设计；Lab79唯一小文件校验测试、双审、构建与两宽局部网页验收通过 |\n| 1310模型服务 | 完整12节、6答案、9公式；固定vLLM启动/生成/协议和指标源码、完整安装与请求设计；Lab80一轮七项离线人工协议测试、双章审、构建与两宽局部网页验收通过 |")
edit("research/inference-writing-progress.md",
     "后续继续1310–1311服务与评测；1310的有限入口已固定vLLM v0.29.0/98dff2a81d747d1dba01a47f939f48c3526d4206，15份仓库文本全文、8份定点，接续缺口见reading/inference-service-vllm-intake.md。没有安装vLLM或运行服务，1310正文尚未写成。",
     "1310正式35,081 B，服务启动、请求终态、流式边界、超时取消、日志及metrics完整展开。Lab80七项人工协议检查一次通过0.012秒，零真实网络或模型请求；最终构建38.21秒、手机/桌面局部网页验收通过。来源、双章审、测试与正式接入分批私有push46c63b8、72e1ed0、5306ef3，本批继续备份网页验收。详见inference-service-progress.md及integration。\n\n后续继续1311同请求的质量/速度/资源比较。固定vLLM v0.29.0的benchmark有限入口已实际阅读，见reading/inference-benchmark-intake.md；它的choices首事件、宽松success和模板路径与本书严格客户端不同，主实验设计将分别定义。没有安装vLLM、运行服务或benchmark。")
edit("research/PROJECT.md", "第十三编1301–1309已有正文", "第十三编1301–1310已有正文")
edit("research/PROJECT.md",
     "1310–1311服务与评测继续制作；1310有限入口固定vLLM v0.29.0，源码已读与未读边界见 `reading/inference-service-vllm-intake.md`。当前197篇文章加7导航",
     "1310服务章已完成固定vLLM启动/生成/协议与指标来源、完整读者操作设计、Lab80一轮七项离线协议测试、双章审和手机/桌面局部验收；没有安装引擎或运行真实服务。正文分批私有push至5306ef3，本批继续同步网页记录。1311服务评测继续制作，固定版本benchmark有限入口见 `reading/inference-benchmark-intake.md`，没有性能成绩。当前198篇文章加7导航")
print(json.dumps({"source_records_verified": len(received), "screenshots_verified": len(shots), "formal": ui["source"], "status": "1310 bounded acceptance received; whole goal remains active"}, ensure_ascii=False))
