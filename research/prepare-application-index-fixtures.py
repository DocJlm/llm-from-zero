"""Author Lab87 inputs and expectations BEFORE the index implementation exists.

No parser or index implementation is imported. This is data preparation, not a run.
"""
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/87-traceable-index"
COLLECTION = "course-index-demo"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def put(relative, raw):
    path = LAB / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)


def source(doc, revision):
    return dict(collection_id=COLLECTION, doc_id=doc, source_revision=revision)


def main():
    if LAB.exists():
        raise SystemExit("refuse to overwrite already authored fixtures")
    LAB.mkdir()
    card1 = (ROOT / "research/reading/application-index-examples/C01-card-v1.md").read_bytes()
    card2 = (ROOT / "research/reading/application-index-examples/C01-card-v2.md").read_bytes()
    originals = [
        ("C01", "card-v1", "C01-card-v1.md", card1),
        ("C01", "card-v2", "C01-card-v2.md", card2),
        ("MIRROR-C01", "mirror-v1", "MIRROR-C01-v1.md", card1),
        ("NOTES", "notes-v1", "NOTES-v1.md", (
            "# 观察笔记\n\n"
            "## 记录\n\n"
            "我们先保存原件，再记录它经过哪些处理。后来有人修正了学习率，旧截图仍然可能出现在聊天里。"
            "如果只记住一句话而忘了它来自哪一版资料，回答看起来流畅，却无法解释数值为什么不同。"
            "这份笔记把长段落留在同一个结构块里，让窗口切片暴露重叠和上下文的取舍。"
            "读者应当能从片段回到原文，也能发现某个片段只有半句，不能把长度合适误认为证据完整。\n\n"
            "## 记录\n\n"
            "同名小节也有各自的位置。这里有行内分隔符\u2028它仍属于同一条Markdown源行；还有组合字符e\u0301。\n\n"
            "## 空节\n\n"
            "### 只有标题\n"
        ).encode("utf-8")),
        ("TABLE", "table-v1", "TABLE-v1.md", (
            "# 课堂预算\n\n"
            "| 项目 | 上限（次） | 注记 |\n"
            "| :--- | ---: | --- |\n"
            "| 查卡 | 2 | 名称含转义管道A\\|B |\n"
            "| 更新 | 1 | 只算一次 |\n"
            "| 长备注 | 3 | 这条备注故意保留较长的原始表行，检查程序是否仍把整行保留下来；"
            "它不应该为了满足片段目标长度删掉后半个单元格，也不应该声称已经证明某种检索质量更好。 |\n"
            "| 复核 | 4 | 人工阅读 |\n\n"
            "表内次数是作者给定的课堂限制，不是执行统计。\n"
        ).encode("utf-8")),
        ("CODE", "code-v1", "CODE-v1.md", (
            "# 代码原件\n\n"
            "下面围栏中的井号属于示例内容，不能生成新的资料标题。\n\n"
            "```python\n"
            "# 这不是Markdown标题\n"
            "learning_rate = 0.25\n"
            "note = '这里只保存文字，不运行这个围栏；较长的代码块保持原子性，长度超出目标时要留下提示。'\n"
            "print(learning_rate)\n"
            "```\n"
        ).encode("utf-8")),
        ("EMPTY", "empty-v1", "EMPTY-v1.md", b" \r\n\t\r\n"),
        ("REMOVED", "removed-v1", "REMOVED-v1.md", (
            "# 临时通知\n\n这份通知在S1退出当前资料集，在S2以同一个修订重新加入。\n"
        ).encode("utf-8")),
        ("ADDED", "added-v1", "ADDED-v1.md", (
            "# 新增说明\n\nC01的新修订把学习率记为0.1。先检查版本，再引用这个数。\n"
        ).encode("utf-8")),
    ]
    manifest = {"schema_version": "source-manifest-v1", "collection_id": COLLECTION, "sources": []}
    for doc, rev, filename, raw in originals:
        put("sources/" + filename, raw)
        manifest["sources"].append({
            "source": source(doc, rev), "path": filename, "raw_sha256": sha(raw), "raw_bytes": len(raw),
            "origin": "book_author_original_teaching_fixture",
        })
    put("source-manifest.json", encoded(manifest))
    common = {
        "schema_version": "pipeline-v1", "normalization": "utf8-lf-v1",
        "parser": {"implementation": "markdown-it-py", "version": "4.2.0", "mdurl_version": "0.1.2",
                   "preset": "commonmark", "html": False, "enable": ["table"],
                   "supported_top_level": ["heading", "paragraph", "fence", "table"],
                   "structure_policy": "source-blocks-v1"},
        "chunker": {"implementation": "source-chunks-v1", "max_body_codepoints": 80, "overlap_codepoints": 16,
                    "context_join": "context-texts-then-body-separated-by-one-LF"},
        "limits": {"max_raw_bytes": 16384, "max_blocks_per_source": 128,
                   "max_chunks_per_source": 256, "max_sources_per_stage": 32},
    }
    changed = copy.deepcopy(common)
    changed["chunker"].update(max_body_codepoints=48, overlap_codepoints=12)
    pipelines = {"schema_version": "pipeline-profiles-v1", "profiles": {"P1": common, "P2": changed}}
    put("pipeline.json", encoded(pipelines))
    profiles = {"schema_version": "actor-profiles-v1", "actors": {
        "learner": {"groups": ["learner"]}, "teacher": {"groups": ["teacher"]}, "visitor": {"groups": []}}}
    put("profiles.json", encoded(profiles))
    bydoc = {doc: source(doc, rev) for doc, rev, _, _ in originals}
    bydoc["C01"] = source("C01", "card-v1")

    def stage(label, docs, config, revoke=False):
        return {"label": label, "pipeline_profile": config, "sources": [
            {"source": copy.deepcopy(bydoc[doc]), "access": {
                "policy_id": "access-" + doc,
                "revision": "access-v2" if doc == "MIRROR-C01" and revoke else "access-v1",
                "allow_groups": ([] if revoke else ["teacher"]) if doc == "MIRROR-C01" else ["learner", "teacher"],
            }} for doc in docs]}

    docs0 = ["C01", "MIRROR-C01", "NOTES", "TABLE", "CODE", "EMPTY", "REMOVED"]
    s0 = stage("S0", docs0, "P1")
    bydoc["C01"] = source("C01", "card-v2")
    docs1 = ["C01", "MIRROR-C01", "NOTES", "TABLE", "CODE", "EMPTY", "ADDED"]
    s1 = stage("S1", docs1, "P1", True)
    s2 = stage("S2", docs1 + ["REMOVED"], "P1", True)
    s3 = stage("S3", docs1 + ["REMOVED"], "P2", True)
    stages = {"schema_version": "index-stages-v1", "stages": [s0, s1, s2, s3]}
    put("stages.json", encoded(stages))
    put("location.schema.json", (ROOT / "research/reading/application-index-location-v1.schema.json").read_bytes())
    # Entire independent boundary texts, including their exact normalization choices.
    boundaries = [
        ("B01", "header_only_table", "# 单表\n\n| 项目 | 次数 |\n| --- | --- |\n", "accepted"),
        ("B02", "combining_window", "a" * 79 + "e\u0301尾\n", "accepted"),
        ("B03", "cr_and_no_final_lf", "# 标题\r\r中A🙂e\u0301\r尾", "accepted"),
        ("B04", "heading_without_body", "# 外层\n\n## 独立节\n", "accepted"),
        ("B05", "escaped_pipe", "| 项目 | 说明 |\n| --- | --- |\n| A\\|B | 原样 |\n", "accepted"),
        ("B06", "unicode_line_separator", "第一部分\u2028第二部分\n", "accepted"),
        ("B07", "html_is_literal", "<section>保留原文</section>\n", "accepted"),
        ("B08", "indented_fence", "  ```txt\n  # 代码\n  ```\n", "accepted"),
    ]
    boundary_records = []
    for bid, name, body, status in boundaries:
        raw = body.encode("utf-8")
        put(f"boundary-inputs/{bid}.md", raw)
        boundary_records.append({"id": bid, "name": name, "file": f"boundary-inputs/{bid}.md",
                                 "text": body, "raw_sha256": sha(raw), "expected_status": status})
    put("boundary-inputs.json", encoded(boundary_records))
    invalid = []

    def bad(bid, kind, payload, expected):
        invalid.append({"id": bid, "kind": kind, "input": payload, "expected_error": expected})

    for bid, raw, err in [
        ("I01", bytes.fromhex("eda080"), "invalid_utf8"),
        ("I02", b"\xef\xbb\xbfA\n", "bom_not_in_contract"),
        ("I03", b"A\x00B\n", "nul_not_in_contract"),
    ]:
        bad(bid, "raw", {"encoding": "hex", "value": raw.hex()}, err)
    for bid, body, err in [
        ("I04", "# 未闭合\n\n```python\nprint(1)\n", "unclosed_fence"),
        ("I05", "| A | B |\n| --- | --- |\n| 1 |\n", "table_shape_mismatch"),
        ("I06", "| A | B |\n| --- | --- |\n| 1 | 2 | 3 |\n", "table_shape_mismatch"),
        ("I07", "# 清单\n\n- 第一条\n- 第二条\n", "unsupported_structure"),
        ("I08", "[ref]: https://example.invalid/\n", "uncovered_source"),
        ("I09", "x" * 16385, "source_too_large"),
        ("I10", "> 引用段\n", "unsupported_structure"),
    ]:
        bad(bid, "raw", {"encoding": "utf8", "value": body}, err)
    c01 = copy.deepcopy(manifest["sources"][0])
    bad("I11", "manifest_entry", {**c01, "raw_sha256": "0" * 64}, "source_hash_mismatch")
    bad("I12", "manifest_entry", {**c01, "path": "../source-manifest.json"}, "source_path_outside")
    bad("I13", "manifest_entry", {**c01, "path": "C:/outside-not-an-input.md"}, "source_path_outside")
    bad("I14", "manifest_entry", {**c01, "path": "missing.md"}, "source_missing")
    conflicting = copy.deepcopy(c01)
    conflicting.update(path="C01-card-v2.md", raw_sha256=sha(card2), raw_bytes=len(card2))
    bad("I15", "revision_pair", {"entries": [c01, conflicting]}, "revision_conflict")
    config = copy.deepcopy(common)
    config["chunker"]["overlap_codepoints"] = 80
    bad("I16", "pipeline", config, "invalid_pipeline")
    config2 = copy.deepcopy(common)
    config2["chunker"]["max_body_codepoints"] = 0
    bad("I17", "pipeline", config2, "invalid_pipeline")
    # All complete source-span objects, not a patch shorthand.
    known_span = json.loads((ROOT / "research/reading/application-index-examples/coordinates.json")
                            .read_text(encoding="utf-8"))["learning_rate_span"]
    for bid, field, value, err in [
        ("I18", "end_codepoint", 35, "codepoint_range_rejected"),
        ("I19", "end_codepoint", 9999, "codepoint_range_rejected"),
        ("I20", "start_byte", 72, "byte_mapping_mismatch"),
        ("I21", "text", "学习率：8。\n", "text_slice_mismatch"),
        ("I22", "start_codepoint", True, "span_schema_rejected"),
    ]:
        bad(bid, "span", {**known_span, field: value}, err)
    # Full malformed cache envelopes, deliberately invalid before their data can be trusted.
    for bid, typ in [("I23", "parse"), ("I24", "chunks")]:
        bad(bid, "cache_envelope", {
            "cache_type": typ, "cache_key": "0" * 64,
            "identity": {"raw_sha256": sha(card1), "configuration": copy.deepcopy(common)},
            "data": [{"kind": "paragraph", "start_codepoint": 99, "end_codepoint": 2}],
            "data_sha256": "0" * 64,
        }, "cache_identity_mismatch")
    bad("I25", "query", {"actor_id": "stranger", "query": "卡片", "index_stage": "S1"}, "unknown_actor")
    bad("I26", "query", {"actor_id": "learner", "query": "卡片", "index_stage": "S0"}, "stale_index")
    bad("I27", "query", {"actor_id": "learner", "query": "卡片", "index_stage": "S1",
                         "allow_groups": ["teacher"]}, "invalid_query")
    dup = copy.deepcopy(s1)
    dup["sources"].append(copy.deepcopy(dup["sources"][0]))
    bad("I28", "stage", dup, "duplicate_document")
    unknown = copy.deepcopy(s1)
    unknown["sources"][0]["source"]["source_revision"] = "not-in-manifest"
    bad("I29", "stage", unknown, "unknown_source")
    bad("I30", "raw", {"encoding": "utf8", "value": "# many\n\n" + "文本\n\n" * 129}, "too_many_blocks")
    put("invalid-inputs.jsonl", ("\n".join(json.dumps(v, ensure_ascii=False) for v in invalid) + "\n").encode("utf-8"))
    expected = {
        "schema_version": "authored-expectations-v1",
        "status": "predictions_frozen_before_index_implementation_not_observations",
        "counts_reason": "C01-v1 and MIRROR share bytes; all other current contents are distinct. P2 changes only chunking.",
        "stage_counts": {
            "S0": {"source_count": 7, "parse_calls": 6, "parse_hits": 1, "chunk_calls": 6, "chunk_hits": 1},
            "S1": {"source_count": 7, "parse_calls": 2, "parse_hits": 5, "chunk_calls": 2, "chunk_hits": 5},
            "S2": {"source_count": 8, "parse_calls": 0, "parse_hits": 8, "chunk_calls": 0, "chunk_hits": 8},
            "S3": {"source_count": 8, "parse_calls": 0, "parse_hits": 8, "chunk_calls": 7, "chunk_hits": 1}},
        "update_events": {
            "S0": {"added": sorted(docs0), "removed": [], "revision_changed": [], "access_changed": [], "reintroduced": [], "pipeline_changed": False},
            "S1": {"added": ["ADDED"], "removed": ["REMOVED"], "revision_changed": ["C01"], "access_changed": ["MIRROR-C01"], "reintroduced": [], "pipeline_changed": False},
            "S2": {"added": [], "removed": [], "revision_changed": [], "access_changed": [], "reintroduced": ["REMOVED"], "pipeline_changed": False},
            "S3": {"added": [], "removed": [], "revision_changed": [], "access_changed": [], "reintroduced": [], "pipeline_changed": True}},
        "access": {
            "S0": {"learner_docs": sorted(set(docs0) - {"MIRROR-C01", "EMPTY"}),
                   "teacher_docs": sorted(set(docs0) - {"EMPTY"}), "visitor_docs": []},
            "S1": {"learner_docs": sorted(set(docs1) - {"MIRROR-C01", "EMPTY"}),
                   "teacher_docs": sorted(set(docs1) - {"MIRROR-C01", "EMPTY"}), "visitor_docs": []},
            "S2": {"learner_docs": sorted(set(docs1 + ["REMOVED"]) - {"MIRROR-C01", "EMPTY"}),
                   "teacher_docs": sorted(set(docs1 + ["REMOVED"]) - {"MIRROR-C01", "EMPTY"}), "visitor_docs": []},
            "S3": {"learner_docs": sorted(set(docs1 + ["REMOVED"]) - {"MIRROR-C01", "EMPTY"}),
                   "teacher_docs": sorted(set(docs1 + ["REMOVED"]) - {"MIRROR-C01", "EMPTY"}), "visitor_docs": []}},
        "coordinates": {"C01-card-v1-learning-rate": known_span,
                        "B03_normalized": "# 标题\n\n中A🙂e\u0301\n尾",
                        "B06_source_line_count": 1, "B02_first_body": "a" * 79 + "e",
                        "B02_second_body": "a" * 15 + "e\u0301尾\n",
                        "B04_only_body": "## 独立节\n", "B04_context": "# 外层\n"},
        "invariants": [
            "Every body/context round-trips to raw bytes, with CRLF mapped rather than guessed.",
            "Same text under two source identities yields equal payload hashes but distinct chunk identities.",
            "Two NOTES headings named 记录 have different source positions; an empty leaf heading is retained.",
            "CODE fence retains the inner hash and whole original code; oversized body is flagged.",
            "TABLE escaped pipe is one cell, long row is atomic; no partial table line.",
            "B01 has header-only body, not an invented empty data row.",
            "B02 demonstrates that codepoint windowing may split a grapheme cluster.",
            "Changing only chunker reuses parsed blocks but changes all pipeline-bound chunk IDs.",
            "Every incremental stage equals a separate cache-cold full rebuild on current records.",
            "REMOVED has no S1 current chunks, retains its S0 audit history, and reappears with the same chunk IDs in S2.",
            "MIRROR access revocation applies even though neither raw bytes nor chunk boundaries changed.",
            "All failed stage attempts leave active index, history, and caches unchanged.",
            "Existing output directory, duplicate --out and abbreviated --o are refused without overwriting.",
        ],
        "invalid_ids": [v["id"] for v in invalid],
        "expected_invalid_errors": {v["id"]: v["expected_error"] for v in invalid},
    }
    put("expectations.json", encoded(expected))
    put("requirements.txt", b"markdown-it-py==4.2.0\nmdurl==0.1.2\njsonschema==4.26.0\n")
    put("FIXTURES.md", (
        "# Lab87原创输入冻结\n\n"
        "这些是作者预先给定的教学原件、四次目标快照和错误样例，不是模型输出或实验观察。"
        "冻结时还没有index.py/test_index.py；expectations.json中的次数来自对来源身份与缓存键设计的手工计数。\n\n"
        "C01-v1和MIRROR字节相同但doc_id/权限不同；原件中的标题不会替代manifest身份。"
        "C01两版及EMPTY保留CRLF，其余原件为UTF-8/LF。边界输入包含组合重音、U+2028和单独CR，"
        "这些码点不能由编辑器自动替换。\n\n"
        "invalid-inputs.jsonl每行保存完整坏输入；hex仅用于非法UTF-8等原始字节。"
        "I23/I24为完整坏缓存信封，不是一次真实缓存命中的记录。测试还需从实际缓存做受控损坏，检查错误不推进active。\n\n"
        "九个来源修订文件、八个边界原件和三十条坏输入已经写出；尚未执行完整索引。"
        "实现不得读取expectations.json来构造输出。完整设计见research/reading/application-index-lab-design-v2.md。\n"
    ).encode("utf-8"))
    files = [{"path": p.relative_to(ROOT).as_posix(), "bytes": len(p.read_bytes()), "sha256": sha(p.read_bytes())}
             for p in sorted(LAB.rglob("*")) if p.is_file()]
    report = {"status": "original_inputs_authored_before_implementation", "implementation_exists": (LAB / "index.py").exists(),
              "source_revisions": len(originals), "boundary_inputs": len(boundaries), "invalid_inputs": len(invalid),
              "source_texts": [{"doc_id": d, "revision": r, "text": raw.decode("utf-8")} for d, r, _, raw in originals],
              "files": files}
    path = ROOT / "research/application-index-fixtures-freeze-v1.json"
    with path.open("xb") as stream:
        stream.write(encoded(report))
    print(json.dumps({"files": len(files), "source_revisions": len(originals), "boundary_inputs": len(boundaries),
                      "invalid_inputs": len(invalid), "implementation_exists": report["implementation_exists"]}))


if __name__ == "__main__":
    main()
