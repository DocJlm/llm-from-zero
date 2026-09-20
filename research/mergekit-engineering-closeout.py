"""Materialize a manually authored reading ledger, then freeze this bounded study."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"
PREFIX = "mergekit-engineering-"
COMMIT = "9eeb539892c6753b032ea164e818b44a8c7a401b"

# These are explicit records of completed reading, not inferred from downloads/AST.
OBSERVATIONS = {
    "README.md": "阅读全文、配置/词表/LoRA/演化入口；用法宣传不代替性能证据，未执行命令。",
    "pyproject.toml": "版本0.1.5，Python/Transformers/PEFT和可选vLLM依赖，许可字段；未安装。",
    "docs/merge_methods.md": "全部方法介绍读完；核心实现仅追线性与generalized task arithmetic，其他方法只登记入口。",
    "docs/evolve.md": "CMA-ES、任务度量、软预算与磁盘需求；验证数据选择是额外信息消耗。",
    "examples/ties.yml": "核base、model weights/density、normalize与dtype示例，未载入所列模型。",
    "examples/linear.yml": "核线性方法weight与dtype配置；与TA归一化默认不同。",
    "mergekit/config.py": "models/slices/modules互斥、tokenizer两种接口互斥、filter子串、深度插值、referenced_models的set语义。",
    "mergekit/common.py": "revision和adapter表示，LoRA物化/cache身份，dtype与数值后缀；未执行外部模型加载。",
    "mergekit/options.py": "dtype/cache/seed/设备/unsafe选项和out_shard_size帮助单位不符实际字节。",
    "mergekit/merge.py": "计划执行到保存、donor配置与词表复制、auto模板、失败日志；未见这条流程自动质量验收。",
    "mergekit/plan.py": "源与slice正规化、base加入、分层参数、vocabulary-axis对齐与save计划。",
    "mergekit/parameter_resolver.py": "按层次首个匹配返回；shared/input/non-base范围，缺required时报错。",
    "mergekit/merge_methods/registry.py": "当前TA/TIES/DARE默认normalize/rescale精确核验；其他注册项不冒认实现已读。",
    "mergekit/merge_methods/generalized_task_arithmetic.py": "每张量差、稀疏、先加权再选符号、分母与lambda；base-only行为。",
    "mergekit/merge_methods/linear.py": "输入类型提升、weighted sum和可选归一化；force行仍须经过此操作。",
    "mergekit/merge_methods/preprocessing.py": "词表轴形状预处理、显式unsafe裁剪；不能证明token语义。",
    "mergekit/merge_methods/dtype.py": "共享类型选择，混合fp16/bf16提升；不等于所有方法内部统一fp32。",
    "mergekit/sparsify.py": "L1/L2/linf恢复、top-k逐张量、Bernoulli、eps和零保留路径；核心结论聚焦TIES/DARE。",
    "mergekit/tokenizer/config.py": "source默认union属于已提供对象的默认，不是顶层总默认；force和特殊来源。",
    "mergekit/tokenizer/build.py": "union基座流水线、token字串映射与加载失败后备、无效ID裁剪边界。",
    "mergekit/tokenizer/embed.py": "已有行、缺行来源、force前置、均值padding、vocabulary轴回置。",
    "mergekit/io/tensor_writer.py": "按字节分片/索引/单大张量、异步缓冲与共享storage回退；非内存峰值保证。",
    "mergekit/scripts/extract_lora.py": "模型差SVD/截断rank与epsilon、全矩阵modules_to_save、配置base revision遗漏条件。",
    "mergekit/evo/config.py": "任务度量/模板默认、benchmark名称拦截不验证真实数据split。",
    "mergekit/evo/actors.py": "on-disk/in-memory/vLLM合并及评测调用差异、量化用于评测、临时目录处理。",
    "mergekit/scripts/evolve.py": "弃用警告、候选搜索与最优重建、限制组合、保存；未执行CMA-ES。",
    "mergekit/_data/architectures/llama.json": "Llama模块/权重及词表轴声明；不宣称所有Llama版本都已兼容验收。",
    "mergekit/architecture/__init__.py": "按architecture描述检查及allow_crimes绕过；infer_architecture内核未读。",
    "mergekit/evo/helpers.py": "metric乘weight求和、lm_eval入口与单独模型评测封装，不自动生成隔离测试集。",
    "mergekit/merge_methods/base.py": "只读参数定义/合同/组张量检验、调用与dtype解析、group执行；未读batch binding等其余范围。",
    "mergekit/merge_methods/task_adapter.py": "计划适配器的输入验证、参数/预处理到方法调用、passthrough。",
    "mergekit/io/tasks.py": "只读LoaderCache、实际load/gather、save/finalize/return；未读全部加载转换/WriterTask定义。",
}
PARTIAL = {
    "mergekit/merge_methods/base.py": [[78,191],[228,307],[357,485],[615,655]],
    "mergekit/io/tasks.py": [[1,57],[110,175],[206,271]],
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path, content):
    if path.exists():
        raise FileExistsError(path)
    path.write_text(content, encoding="utf-8")


def dump(path, obj):
    write_new(path, json.dumps(obj, ensure_ascii=False, indent=2)+"\n")


def manifests():
    return [json.loads((ROOT/f"research/manifests/{PREFIX}{name}.json").read_text(encoding="utf-8")) for name in ("source", "supplement")]


def ledger():
    records = []
    official_web = []
    for m in manifests():
        for f in m["files"]:
            assert sha(ROOT/f["path"]) == f["sha256"], f["path"]
            if "repo_path" not in f:
                official_web.append(f)
                continue
            rel = f["repo_path"]
            ranges = PARTIAL.get(rel, [[1, f["lines"]]])
            records.append({"path": f["path"], "repo_path": rel, "sha256": f["sha256"], "file_lines": f["lines"], "read_ranges_inclusive": ranges, "read_lines": sum(b-a+1 for a,b in ranges), "status": "partial_read" if rel in PARTIAL else "full_file_read", "observation": OBSERVATIONS[rel], "url": f"https://github.com/arcee-ai/mergekit/blob/{COMMIT}/{rel}"})
    assert len(records) == len(OBSERVATIONS) == 32
    peft = []
    selected = {
        "peft-merging.txt": ([[185,401]], "正文可见文本含TIES示例/IA3段，4bit基座+adapter操作与完整物化区分；未执行示例，动态隐藏tab未声称全部审阅。"),
        "peft-lora.txt": ([[1042,1199]], "Post-Training→Merge LoRA weights整节，返回值、merge/unmerge与多适配器API；未全文阅读整份LoRA文档，图未视觉核验。"),
        "peft-checkpoints.txt": ([[185,288],[636,669]], "PEFT files与Model storage两节全文；adapter-only格式、完整模型合并及受限量化设置；中间转换格式段未全文读。"),
    }
    for f in official_web:
        name = Path(f["path"]).name
        if name not in selected:
            continue
        ranges, note = selected[name]
        peft.append({"path": f["path"], "url": f["url"], "sha256": f["sha256"], "read_ranges_inclusive": ranges, "status": "section_read", "observation": note})
    full = sum(x["status"] == "full_file_read" for x in records)
    lines = sum(x["read_lines"] for x in records)
    data = {"date": "2026-09-20", "commit": COMMIT, "counts": {"full_files": full, "partial_files": len(records)-full, "read_source_lines": lines, "versioned_web_articles_with_explicit_scope": len(peft)}, "scope_policy": "Manual record of actual reading; acquisition status is retained separately and does not establish reading. Some earlier tool output was truncated; omitted ranges were separately displayed before recording full_file_read.", "source_reading": records, "peft_reading": peft, "not_read_or_executed": ["Other merge-method implementations, full architecture inference, full method base/io task files outside ranges.", "PEFT internals and dynamic unrendered tabs/diagram visuals.", "TIES/DARE papers are separate researchers' tasks, not reread here.", "No upstream import/install/model download/merge/inference/benchmark/deployment."]}
    dump(READING/f"{PREFIX}reading-ledger.json", data)
    md = ["# mergekit 工程研究实际阅读台账", "", "日期：2026-09-20。源码固定 `"+COMMIT+"`。", "", f"共 {full} 个文件全文、{len(records)-full} 个文件部分，共 {lines} 行源码/仓库文档；另读3个版本化PEFT页面的以下范围。此行数包含仓库文档与配置，不是全部可执行代码行。", "", "获取清单中的 acquired_not_read 保留获取时历史状态；本表才记实际阅读。工具输出被截断处已另显式补读。", "", "| 源文件 | 实读行号（含端点） | 观察 |", "|---|---|---|"]
    for r in records:
        scope = ", ".join(f"{a}–{b}" for a,b in r["read_ranges_inclusive"])
        md.append(f"| `{r['repo_path']}` | {scope} | {r['observation']} |")
    md += ["", "每个源文件的字节 SHA256 与官方固定链接见同名 JSON；本表不把观察扩写成未做的运行验证。", "", "| PEFT 固定页面 | TXT实读行 | 观察 |", "|---|---|---|"]
    for r in peft:
        scope = ", ".join(f"{a}–{b}" for a,b in r["read_ranges_inclusive"])
        md.append(f"| [{Path(r['path']).name}]({r['url']}) | {scope} | {r['observation']} |")
    md += ["", "未读完整库、其他merge方法内核、PEFT内核；没有把动态隐藏tab、LoRA插图算成完整视觉审阅。TIES/DARE原论文另有分工，本批不重复计数。没有真实模型合并、质量、内存、速度或兼容性实测。", ""]
    write_new(READING/f"{PREFIX}reading-ledger.md", "\n".join(md))
    print(json.dumps(data["counts"]))


def freeze():
    artifacts = []
    for folder in (ROOT/"research", ROOT/"research/manifests", READING):
        artifacts += [p for p in folder.glob(PREFIX+"*") if p.is_file() and p.name != PREFIX+"freeze.json"]
    source_paths = {ROOT/f["path"] for m in manifests() for f in m["files"]}
    def identity(p):
        return {"path": p.relative_to(ROOT).as_posix(), "bytes": p.stat().st_size, "sha256": sha(p)}
    frozen = {"schema": 1, "date": "2026-09-20", "commit": COMMIT, "scope": "Bounded official mergekit engineering source study and independent scalar arithmetic; no upstream or model execution.", "artifacts": [identity(p) for p in sorted(set(artifacts))], "sources": [identity(p) for p in sorted(source_paths)]}
    frozen["counts"] = {"artifacts": len(frozen["artifacts"]), "sources": len(frozen["sources"]), "bytes": sum(e["bytes"] for key in ("artifacts","sources") for e in frozen[key])}
    path = READING/f"{PREFIX}freeze.json"
    dump(path, frozen)
    verify(path)


def verify(path):
    frozen = json.loads(path.read_text(encoding="utf-8"))
    for key in ("artifacts", "sources"):
        for row in frozen[key]:
            p = ROOT/row["path"]
            assert p.stat().st_size == row["bytes"] and sha(p) == row["sha256"], row["path"]
    # Check the historical acquisition identities independently of the new freeze.
    acquisition_count = 0
    for m in manifests():
        for f in m["files"]:
            assert sha(ROOT/f["path"]) == f["sha256"], f["path"]
            acquisition_count += 1
    print(json.dumps({"status": "freeze_verified", "freeze_sha256": sha(path), "counts": frozen["counts"], "acquisition_identities_verified": acquisition_count}))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["ledger", "freeze", "verify"])
    args = p.parse_args()
    if args.action == "ledger":
        ledger()
    elif args.action == "freeze":
        freeze()
    else:
        verify(READING/f"{PREFIX}freeze.json")
