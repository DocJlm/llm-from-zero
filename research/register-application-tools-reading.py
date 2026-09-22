"""Record only the explicit reading performed on 2026-09-22, plus file identities."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def identity(name):
    path = ROOT / name
    raw = path.read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save(name, value):
    with (ROOT / name).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    main_notes = [
        ("986a81", "摘要、引言：少量人工工具演示启动自监督数据构造；不等于零人工先验或已具执行权限。"),
        ("986a81", "图1示例、图2采样/执行/过滤、调用编码与采样位置；主文GPT-J参数数值与引用标题有差异。"),
        ("986a81", "图3标注提示和损失公式：带结果与两条对照的较小损失相比；筛选前缀位置与微调插入位置不同。"),
        ("c6f476", "表1五工具、训练/推理过程；Atlas、BM25、计算、翻译、日期的输入输出职责不同。"),
        ("c6f476", "表2阈值下数据量、§4设置和评价：无保留调用文档移除；改造贪心和每输入最多一次调用。"),
        ("c6f476", "表3 LAMA/数学与QA评价说明：提取答案窗口、禁用工具及基线条件限定结论。"),
        ("6ace9e", "表4 QA/时间、表5多语言：并非全胜大模型；TEMP LAMA很少用日历；QA列误标为LAMA。"),
        ("6ace9e", "图4规模与§4.3语言建模：困惑度测工具关闭模式；观察到的规模趋势不是普遍能力阈值。"),
        ("6ace9e", "相关工作与限制：多调用链、交互修正与工具成本未由主实验解决，附录G另扩展LLaMA。"),
        ("bc5be8", "结论与参考开始：自监督筛选仍依赖既定API及提示；大模型比较只成立于指定任务。"),
        ("bc5be8", "参考列表：NLLB、Atlas、检索与结构模型来源可辨认，引用条目不等于已读其正文。"),
        ("bc5be8", "参考列表：Natural Questions、外部检索增强和规模研究列出；本轮没有打开这些全文。"),
        ("bc5be8", "参考列表至末尾：GPT-J引用标题为6B，与正文6.7B不同；没有据引用替代源码核查。"),
    ]
    extra_notes = [
        ("00a1a0", "附录A默认与计算/翻译特殊采样阈值；Atlas-large标注与xxl推理不同；计算/日期/翻译启发式。"),
        ("00a1a0", "QA、WikiSearch、Calculator完整few-shot提示；百分号/千位逗号示意不是已经验证的Python语法。"),
        ("00a1a0", "翻译提示、B训练设置及C评价模板：8张A100约10小时为作者报告；LLaMA QA提示另设。"),
        ("dbecc7", "C.5、D DATESET的9400条模板设计与日期条件；示例星期疑点保留，未当日历实测。"),
        ("dbecc7", "E top-k消融与F失败类型开头：调用/未调用子集变化；损失下降不是结果相关性保证。"),
        ("dbecc7", "表4正负示例及F余下错误类型：不相关0.92示例低于默认阈值1；工具选择和结果整合均可错。"),
        ("33bbf2", "G动机/方法/结果和表5：LLaMA WikiSearch位置数改2；数据量、提示和底座同时需保留。"),
        ("33bbf2", "表6评分/生成模型消融、工具强度讨论：补充写GPT-2评分器，不能忽略与主方法M记号的待核差异。"),
        ("33bbf2", "表7提示影响、表8混合成绩及G.5计算器失败：401条数据未引出调用，作者解释是待验证假说。"),
        ("33bbf2", "补充参考列表结尾至DeepSpeed：文献已辨认，相关训练实现和数据全文未读。"),
    ]
    units = []
    artifacts = []
    for part, folder, notes in [
        ("main", "pages", main_notes),
        ("supplement", "supplement-pages", extra_notes),
    ]:
        for page, (chunk, observation) in enumerate(notes, 1):
            prefix = f".references/application-tools-toolformer/{folder}"
            text_path = f"{prefix}/{page:02}.txt"
            image_path = f"{prefix}/page-{page:02}.png"
            artifacts.extend([identity(text_path), identity(image_path)])
            units.append({"part": part, "physical_page": page,
                          "text_read": True, "image_personally_viewed": True,
                          "text_path": text_path, "image_path": image_path,
                          "chunk": chunk, "observation": observation})
    save("research/reading/application-tools-toolformer-ledger.json", {
        "date": "2026-09-22", "reader": "root",
        "status": "main_13_and_supplement_10_pages_text_and_images_read",
        "units": units, "main_figures": 4, "main_tables": 5, "supplement_tables": 8,
        "exclusions": ["linked papers", "model or training code", "dataset full contents",
                       "independent review", "training or model execution"],
    })
    protocol_root = ".references/application-tools-protocol"
    openai_path = f"{protocol_root}/openai-function-calling.raw"
    claude_path = f"{protocol_root}/claude-handle-tool-calls.raw"
    save("research/reading/application-tools-protocol-ledger.json", {
        "date": "2026-09-22", "reader": "root",
        "units": [
            {"path": openai_path, "status": "selected_ranges_read",
             "total_lines": len((ROOT / openai_path).read_text(encoding="utf-8").splitlines()),
             "ranges_1_based_inclusive": [[1,106],[196,268],[475,518],[567,680],
                                          [773,796],[831,863],[987,1140]],
             "chunks": ["6d37d2", "3daad4", "974ea9", "45cbba", "1b8ac2"],
             "observation": "采用Responses平铺function定义、arguments字符串、call_id结果关联、保留output及reasoning项目；strict为支持子集并不代替授权。",
             "truncation_note": "3daad4合并输出中部曾截断；重要处理/配置范围后续单独补读，未声称其余SDK语言和整篇指南读完。"},
            {"path": claude_path, "status": "full_frozen_page_text_read",
             "total_lines": len((ROOT / claude_path).read_text(encoding="utf-8").splitlines()),
             "chunks": ["6d37d2"],
             "observation": "客户端tool_use.input对象、user/tool_result.tool_use_id关联、结果消息相邻及块排序；server/toolset分支另有要求。",
             "exclusions": "所有外链页面；客户端严格模式后端矩阵；SDK源码；实际API运行"},
        ],
        "independent_review": "not_performed", "api_execution": False,
    })
    acquisition = json.loads((ROOT / protocol_root / "acquisition.json").read_text(encoding="utf-8"))
    acquisition.append(json.loads((ROOT / ".references/application-tools-toolformer/supplement-acquisition.json").read_text(encoding="utf-8")))
    for record in acquisition:
        current = identity(record["path"])
        assert current["bytes"] == record["bytes"] and current["sha256"] == record["sha256"]
    notes = [identity(f"research/reading/{name}") for name in (
        "application-tools-toolformer-primary.md", "application-tools-toolformer-ledger.json",
        "application-tools-protocol-primary.md", "application-tools-protocol-ledger.json")]
    save("research/manifests/application-tools-sources.json", {
        "registered_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Fixed public sources and all 46 derived page text/PNG identities; explicit reading ledger is separate from acquisition.",
        "sources": acquisition, "derived_artifacts": artifacts, "reading_artifacts": notes,
        "identity_verification_passed": True,
        "upstream_committed": False, "api_or_model_experiment_performed": False,
    })
    print(json.dumps({"sources_verified": len(acquisition), "derived_files": len(artifacts),
                      "pages_read_with_images": len(units), "reading_files": len(notes)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
