"""Register explicit, actually read units and source identities; never infer reading from download."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".references/application-sparse-sources"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def save_new(name, data):
    with (ROOT / name).open("xb") as stream:
        stream.write((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


units, tutorials = [], []
specs = [
    ("all-in-rag", "docs/chapter4/11_hybrid_search.md", "full_text_re_read",
     "正文、内嵌代码、保存输出与两道练习题面；不执行服务或图片编码。",
     "BM25主体未固定IDF；示例实际使用其他向量生成器；单路与融合查询过滤条件不一致。",
     ["b593c6", "e292e0", "7ea5a9"]),
    ("all-in-rag", "code/C4/01_hybrid_search.py", "full_source_re_read",
     "完整源码与注释，未执行。",
     "BGE-M3向量生成与Milvus融合；AnnSearchRequest未带单路search_filter，前后drop_collection均未执行。",
     ["7ea5a9"]),
    ("all-in-rag", "code/C4/01_hybrid_search_v2.py", "full_source_re_read",
     "首次宽输出中部截断，后用1–165与166–末行完整补读。",
     "SigLIP文本模型与TF-IDF分开；没有声明中文分词，未固定依赖；不算BM25实现。",
     ["ed13cd", "44e685"]),
    ("all-in-rag", "docs/chapter8/03_index_retrieval.md", "full_text_re_read",
     "全部正文、嵌入源码、Mermaid文本；未额外渲染Mermaid。",
     "正文RRF采用对象id，源码版本不同；索引目录存在不能证明当前资料/模型版本一致。",
     ["043f1e"]),
    ("all-in-rag", "code/C8/rag_modules/retrieval_optimization.py", "full_source_re_read",
     "完整源码与docstring，未导入或执行。",
     "内容MD5合并可覆盖不同来源元数据；top_k*3不会改变内部每路固定k=5，后过滤可能候选不足。",
     ["043f1e"]),
    ("all-in-rag", "code/C8/rag_modules/index_construction.py", "full_source_re_read",
     "完整源码与docstring，未执行。",
     "FAISS持久化/加载以路径存在为条件，无输入版本匹配；代码反序列化分支未运行。",
     ["148808"]),
    ("llm-cookbook", "content/选修-Large Language Models with Semantic Search/2.关键词检索 Keyword Search.ipynb",
     "full_notebook_re_read",
     "全部34 cells的文字/代码/Markdown内示例结果，未执行单元；四张图另列像素记录，外链未读。",
     "cell18误述TF-IDF不含文档频率；cell22变量未先赋值、cell25全角逗号；示例结果不证明顺序执行。",
     ["a6bd95", "fd7c25", "1d821c"]),
    ("llm-cookbook", "content/选修-Large Language Models with Semantic Search/utils.py", "full_source_re_read",
     "完整三个辅助函数，未调用数据库/API。",
     "关键词函数显式带语言过滤和结果上限；服务端词项分析/打分配置没有在此给出。",
     ["148808"]),
]
for repo, relative, status, scope, observation, evidence in specs:
    manifest = load(ROOT / f"research/manifests/datawhalechina--{repo}.json")
    old = next(row for row in manifest["files"] if row["path"] == relative)
    path = ROOT / ".references/datawhalechina" / repo / relative
    current = identity(path)
    assert current["sha256"] == old["sha256"] and current["bytes"] == old["bytes"], relative
    unit = {"id": f"DW-{len(units)+1:02}", "repository": manifest["repository"], "commit": manifest["commit"],
            **current, "status": status, "scope": scope, "observation": observation, "tool_outputs": evidence}
    if path.suffix == ".ipynb":
        notebook = load(path)
        assert len(notebook["cells"]) == 34
        unit.update(cells_read=[0, 33], cell_count=34,
                    stored_output_objects=sum(len(c.get("outputs", [])) for c in notebook["cells"]))
    else:
        unit["lines_read"] = [1, len(path.read_text(encoding="utf-8").splitlines())]
    units.append(unit)
    tutorials.append({**current, "repository": manifest["repository"], "commit": manifest["commit"],
                      "upstream_path": relative, "original_manifest_sha_matched": True})

figures = load(BASE / "cookbook-figures-acquisition.json")
observations = [
    "查询进入搜索系统并输出列表，资料库为另一个对象；没有打分统计或效果比较。",
    "倒排示意color→23,804与sky→804,922，804为交集；TF/DF/长度未给，不能据图算BM25。",
    "无共同词的同义表达示意；模型连线不等于真实模型检索成功记录。",
    "检索、重排、生成分成三个接口示意；不证明重排必需或当今接口版本。",
]
for row, observation in zip(figures, observations):
    current = identity(ROOT / row["path"])
    assert current["sha256"] == row["sha256"]
    units.append({"id": f"DW-figure-{len(units)-7}", **current, "repository": row["repository"],
                  "commit": row["commit"], "status": "pixels_personally_viewed", "scope": "整张配图像素",
                  "observation": observation, "acquisition_git_blob_verified": row["git_blob_sha1"]})
    tutorials.append({**current, "repository": row["repository"], "commit": row["commit"],
                      "upstream_path": row["upstream_path"], "git_blob_sha1_matched": row["git_blob_sha1"]})

for relative, prior in [
    ("code/C3/work_multimodal_dragon_search.py", "research/reading/systems-batch91-rag-fixtures-and-model-adapters.jsonl"),
    ("code/C3/04_multi_milvus.py", "research/reading/systems-batch04-code01.jsonl"),
]:
    old_record = next(json.loads(line) for line in (ROOT / prior).read_text(encoding="utf-8").splitlines()
                      if json.loads(line).get("path") == relative)
    manifest = load(ROOT / "research/manifests/datawhalechina--all-in-rag.json")
    old_file = next(row for row in manifest["files"] if row["path"] == relative)
    current = identity(ROOT / ".references/datawhalechina/all-in-rag" / relative)
    assert current["sha256"] == old_file["sha256"]
    assert old_record["status"] == "full_text_read" and old_record["commit"] == manifest["commit"]
    if "sha256" in old_record:
        assert old_record["sha256"] == current["sha256"]
    units.append({"id": "DW-inherited-" + Path(relative).stem, **current, "repository": manifest["repository"],
                  "commit": manifest["commit"], "status": "prior_full_source_read_inherited_hash_matched",
                  "scope": "C4练习链接源码，继承原实际全文记录；本轮未重新全文读/执行其多模态流程或图片。",
                  "prior_record": prior, "prior_observations": old_record["knowledge_points"],
                  "current_use": "仅闭合参考练习阅读映射，不进入1506非神经词法实验。"})
    tutorials.append({**current, "repository": manifest["repository"], "commit": manifest["commit"],
                      "upstream_path": relative, "original_manifest_sha_matched": True})

primary = []
for row in load(BASE / "acquisition-v1.json"):
    assert row["status"] == "downloaded_not_read"
    current = identity(ROOT / row["path"])
    assert current["sha256"] == row["sha256"]
    primary.append({**current, "url": row["url"], "final_url": row["final_url"],
                    "reading_is_separate": True})
pdf = BASE / "robertson-zaragoza-2009.pdf"
prf_sections = [
    ("PRF-title", [3], "题名/作者/摘要文字完整读取；未看该页图", "actual_title_and_abstract_text_only",
     "署名为Robertson/Zaragoza，PDF元数据Author字段不是署名依据。", ["0453f0"]),
    ("PRF-ranking", [15,16], "§2.5全文与前节尾部；文字和页图", "selected_pages_text_and_pixels",
     "保持排序的变换会丢掉概率校准信息，不能直接把分数称相关概率。", ["5b95a5"]),
    ("PRF-RSJ", [17,18,19], "§3.1全文及§3.2开头；文字和页图", "selected_pages_text_and_pixels",
     "有反馈RSJ的四项计数与0.5平滑；R=r=0导出可为负的IDF形式。", ["5b95a5"]),
    ("PRF-saturation", list(range(22,29)), "§3.4开头至§3.4.5开头，含图3.1–3.3与方程3.6–3.11；文字和页图",
     "selected_pages_text_and_pixels",
     "隐变量eliteness与2-Poisson讨论后选参数化饱和函数，属于简化近似；不宣称唯一精确推导。",
     ["2c0654", "32b70c", "a7d990"]),
    ("PRF-length-variants", [29,30,31], "§3.4.5剩余、§3.5/3.5.1全文与§3.6开头；文字和页图",
     "selected_pages_text_and_pixels",
     "冗长/范围两种长度解释、软归一和BM25完整式；查询词频与(k1+1)等变体需显式说明。",
     ["a7d990", "5b95a5"]),
]
for uid, pages, scope, status, observation, outputs in prf_sections:
    views = []
    for page in pages:
        views.append(identity(BASE / "pdf-plain/robertson-zaragoza-2009" / f"p{page:03}.txt"))
        if page != 3:
            views.append(identity(BASE / "rendered" / f"prf-{page:02}.png"))
    units.append({"id": uid, **identity(pdf), "status": status, "pdf_pages": pages, "scope": scope,
                  "observation": observation, "views": views, "tool_outputs": outputs})
units.extend([
    {"id": "IIR-html-BM25", **identity(BASE / "iir-bm25.html"), "status": "full_page_text_read_formula_alt_incomplete",
     "scope": "BM25页面全部文字；原HTML公式alt有省略，另用PDF核公式。",
     "observation": "不能靠补全HTML alt猜公式；传统IDF、文档与查询词频因素需要区分。", "tool_outputs": ["0f9b3e","44e685"]},
    {"id": "IIR-PDF-BM25", **identity(BASE / "iir-ch11.pdf"), "status": "selected_pages_text_and_pixels",
     "pdf_pages": [14,15,16], "scope": "印刷232–234；§11.4.3全文，图11.1和下一小节开头随页读到；非第11章全文。",
     "observation": "式11.30–11.34完整页图核过；k/b与查询词频项、调参用途和资料范围不同于单一库默认值。",
     "tool_outputs": ["414832"], "views": [identity(BASE / "rendered" / f"iir-{p:02}.png") for p in [14,15,16]]},
    {"id": "Lucene-Javadoc", **identity(BASE / "lucene-10.3.0-bm25.html"), "status": "full_class_page_text_read",
     "scope": "官方10.3.0类页文字，web返回行0–224；不含整个Lucene文档。",
     "observation": "正值IDF形式、docCount/avgFieldLength及参数范围有明确定义，固定版本不称最新。"},
    {"id": "Lucene-source", **identity(BASE / "lucene-10.3.0-BM25Similarity.java"), "status": "full_source_read",
     "lines_read": [1, len((BASE / "lucene-10.3.0-BM25Similarity.java").read_text(encoding="utf-8").splitlines())],
     "scope": "完整单文件含许可头；未读全部基类/SmallFloat，也未运行Lucene。",
     "observation": "TF打分不含(k1+1)，有float重写和压缩长度norm；简单代数同序不意味着数值或逐位兼容。",
     "tool_outputs": ["0f9b3e"]},
])
ledger = {"date": "2026-10-05", "reviewer": "root", "status": "explicit_partial_primary_and_bounded_tutorial_reading",
          "no_global_full_corpus_claim": True, "new_independent_article_count_not_incremented": True,
          "units": units,
          "remaining": ["TF/DF/tokenization/inverted-index primary sections", "Lab88 full input/schema and implementation",
                        "Remaining pages of PRF/IIR not counted as read", "1506 complete chapter and independent/final review"]}
save_new("research/reading/application-sparse-source-ledger.json", ledger)
manifest = {
    "date": "2026-10-05", "scope": "1506 selected sources only; upstream snapshots remain ignored",
    "primary_downloads": primary, "datawhale_current_identities": tutorials,
    "reading_ledger": identity(ROOT / "research/reading/application-sparse-source-ledger.json"),
    "formula_probe": identity(ROOT / "research/application-sparse-formula-probe-v1.json"),
    "hand_input": identity(ROOT / "research/reading/application-sparse-hand-example.json"),
    "pdf_text_and_visual_reading": {"prf": {"text_pages": [3,15,16,17,18,19,*range(22,32)],
                                                "visual_pages": [15,16,17,18,19,*range(22,32)], "total_pdf_pages": 59},
                                  "iir_ch11": {"text_and_visual_pages": [14,15,16], "total_pdf_pages": 17}},
    "acquisition_failures": [
        "web first author PDF fetch timed out; subsequent direct public download succeeded",
        "initial bs4 import failed before downloading; standard-library parser used",
        "pypdf layout warning and excessive spacing retained; plain text plus selected page images used",
        "pdftotext sibling binary absent; no PDF damage inferred; available pdftoppm used",
    ],
    "execution": "Only acquisition, static reading, extraction/rendering and authored arithmetic probe; no upstream notebook/script, model, API, database or Java execution.",
}
save_new("research/manifests/application-sparse-sources.json", manifest)
print(json.dumps({"reading_units": len(units), "primary_downloads": len(primary),
                  "datawhale_files_verified": len(tutorials), "new_notebook_figures_viewed": 4,
                  "prf_pages_visually_read": 15, "iir_pages_visually_read": 3}, ensure_ascii=False))
