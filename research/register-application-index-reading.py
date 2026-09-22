"""Register actual, bounded reading scopes and verify their retained source bytes."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ".references/application-index-sources"


def identity(name):
    raw = (ROOT / name).read_bytes()
    return {"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def write_new(name, value):
    with (ROOT / name).open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def main():
    scopes = [
        {"path": f"{BASE}/commonmark-0.31.2.txt", "ranges": [[581,668],[999,1007],[2592,3157],[4528,5503],[8074,8384]],
         "status": "selected_complete_sections_plus_tabs_intro",
         "sections": ["2.1", "2.2 introduction only", "2.3", "4.2", "4.5", "4.8", "4.9"],
         "chunks": ["d09ede", "c1d1d6", "503fc7"],
         "observation": "码点/行定义、标题/围栏/段落的全部所选示例；未闭合围栏可合法到EOF，解析内容不必是原文原样。"},
        {"path": f"{BASE}/gfm-spec.txt", "ranges": [[1,35],[7489,7861]],
         "status": "version_and_complete_tables_section", "chunks": ["77612d", "d09ede", "c1d1d6"],
         "observation": "0.29-gfm固定页面；4.10与198-205全部示例：表头列数、转义管道、数据列补空/丢弃等影响原文保真。"},
        {"path": f"{BASE}/unicode-tr29-49.txt", "ranges": [[39,105],[692,894]],
         "status": "version_and_section_3_intro_plus_partial_table_1a", "chunks": ["2a58c7"],
         "observation": "Unicode18.0.0/revision49；码点、字素簇、显示字符不同，字素簇计数不约束字节大小；未读完整规则或实现算法。"},
        {"path": f"{BASE}/python-3.13-unicode.txt", "ranges": [[428,714],[916,1035]],
         "status": "selected_encoding_string_and_comparison_ranges", "chunks": ["2a58c7", "046726"],
         "observation": "str与字节、严格解码、规范化/大小写折叠的长度变化；不沿用UTF8涵盖任意码点的宽泛说法。"},
        {"path": f"{BASE}/markdown-it-using.txt", "ranges": [[687,1021],[1335,1569]],
         "status": "selected_parser_and_token_stream_ranges", "chunks": ["e3a8f3", "75b659"],
         "observation": "配置/规则启用、平铺block token及inline children；仅选读，不是整页/整站通读。"},
    ]
    code_scopes = [
        ("main.py", [[34,67],[94,191],[252,274]], ["2a58c7"], "构造、配置、规则启用和parse采用路径，未读全部接口。"),
        ("token.py", [[1,110],[125,178]], ["a09517", "046726", "e3a8f3"], "字段map与content分工、as_dict/from_dict序列化；未读完整文件所有辅助方法。"),
        ("parser_block.py", None, ["ae419c"], "规则顺序、tokenize和parse全文；达到maxNesting会跳过尾部，不能把无异常等同材料全覆盖。"),
        ("rules_core/normalize.py", None, ["a09517"], "全文：CRLF/CR换LF、NUL换替代字符，改变src。"),
        ("rules_block/heading.py", None, ["a09517"], "全文：井号/空白/缩进规则，content去标记与strip，map为单行半开区间。"),
        ("rules_block/fence.py", None, ["c1d1d6"], "全文：默认至少三围栏、同类闭合、EOF接受、getLines去缩进，map含围栏行。"),
        ("rules_block/paragraph.py", None, ["c1d1d6"], "全文：终止规则和strip；map覆盖原行，content已处理。"),
        ("rules_block/table.py", None, ["586687"], "全文：转义分列、补空/略过超额列、行map；歧义与空单元格扩张限制。"),
        ("rules_block/state_block.py", [[1,137],[214,261]], ["ae419c"], "构造/push和getLines/is_code_block；LF行缓存、码点偏移、EOF哨兵、缩进处理，137行的下一方法仅开头。"),
        ("presets/commonmark.py", None, ["586687"], "全文：默认HTML开启、table关闭；本实验另外显式关闭HTML并启用table。"),
    ]
    for relative, ranges, chunks, observation in code_scopes:
        path = f"{BASE}/parser-source/markdown_it/{relative}"
        line_count = len((ROOT / path).read_text(encoding="utf-8").splitlines())
        scopes.append({"path": path, "ranges": ranges or [[1, line_count]],
                       "status": "full_file_read" if ranges is None else "selected_source_ranges",
                       "chunks": chunks, "observation": observation})
    license_path = f"{BASE}/parser-source/markdown_it_py-4.2.0.dist-info/licenses/LICENSE"
    scopes.append({"path": license_path, "status": "full_license_read", "chunks": ["586687"],
                   "observation": "MIT；若后续实质复制/改编代码须保留许可与归属，当前原包仅留忽略目录。"})
    previous_manifest = json.loads((ROOT / "research/manifests/datawhalechina--all-in-rag.json").read_text(encoding="utf-8"))
    selected_paths = [
        "docs/chapter2/04_data_load.md", "docs/chapter2/05_text_chunking.md",
        "code/C2/01_unstructured_example.py", "code/C2/02_character_splitter.py",
        "code/C2/03_recursive_character_splitter.py", "code/C2/04_semantic_chunker.py",
        "docs/chapter2/images/2_1_1.png", "docs/chapter2/images/2_2_1.webp",
    ]
    observations = [
        ("068ba9", "加载—元数据—统一结构的教学路径；234行/内嵌代码/表格/练习全文，未执行PDF策略练习。"),
        ("c8251f,a09517,b625c9", "298行全读，截断尾段补读；标题metadata不等于模型上下文，正文split_text与配套脚本接口不同。"),
        ("b625c9", "脚本全文：partition及类别统计，不验证页码映射；未执行。"),
        ("b625c9", "脚本全文：chunk200/overlap10，打印前5块，无原文位置/版本清单；未执行。"),
        ("b625c9", "脚本全文：实际split_documents，与正文split_text(docs)不同；未执行。"),
        ("b625c9", "脚本全文：CPU语义分块与嵌入设置；未载模型/执行，不宣称更高质量。"),
        ("b625c9", "实际查看官网截图；仅界面示意，未播放视频，非解析效果。"),
        ("b625c9", "实际查看彩色分块图；可见文本边界，不含完整参数/效果评价。"),
    ]
    upstream = []
    for relative, (chunks, observation) in zip(selected_paths, observations, strict=True):
        name = ".references/datawhalechina/all-in-rag/" + relative
        current = identity(name)
        original = next(item for item in previous_manifest["files"] if item["path"] == relative)
        assert current["sha256"] == original["sha256"]
        upstream.append({**current, "upstream_path": relative, "matches_previous_manifest": True})
        scopes.append({"path": name, "status": "image_personally_viewed" if relative.endswith((".png", ".webp")) else "full_text_re_read",
                       "chunks": chunks.split(","), "observation": observation})
    ledger = {"date": "2026-09-22", "reader": "root", "scopes": scopes,
              "new_full_library_or_standard_read_claim": False,
              "tutorial_input_pdf_txt_and_external_links": "not_newly_read_in_this_turn",
              "tutorial_code_execution": False, "model_or_embedding_execution": False,
              "actual_new_execution": "17 authored parser inputs, 23 checks; not Lab87"}
    for scope in scopes:
        if scope.get("ranges"):
            lines = len((ROOT / scope["path"]).read_text(encoding="utf-8").splitlines())
            assert all(1 <= begin <= end <= lines for begin, end in scope["ranges"])
    write_new("research/reading/application-index-source-ledger.json", ledger)
    acquisition = json.loads((ROOT / BASE / "acquisition.json").read_text(encoding="utf-8"))
    for item in acquisition:
        current = identity(item["path"])
        assert current["bytes"] == item["bytes"] and current["sha256"] == item["sha256"]
    probe = json.loads((ROOT / "research/application-index-parser-probe-v1.json").read_text(encoding="utf-8"))
    assert probe["all_passed"] and len(probe["checks"]) == 23
    artifacts = sorted({scope["path"] for scope in scopes} | {
        f"{BASE}/markdown_it_py-4.2.0-py3-none-any.whl",
        "research/reading/application-index-source-notes.md",
        "research/reading/application-index-source-ledger.json",
        "research/application-index-parser-probe-v1.json",
    })
    write_new("research/manifests/application-index-sources.json", {
        "registered_utc": datetime.now(timezone.utc).isoformat(), "sources": acquisition,
        "scope_artifacts": [identity(name) for name in artifacts], "tutorial_sources": upstream,
        "upstream_repository": "datawhalechina/all-in-rag",
        "upstream_commit": previous_manifest["commit"],
        "probe": {"inputs": 17, "checks": 23, "all_passed": True, "chunk": "787d26"},
        "installation": {"markdown-it-py": "4.2.0", "mdurl": "0.1.2", "python": "3.13.7",
                         "unicode_database": "15.1.0", "command_chunk": "ae419c"},
        "snapshots_committed": False, "whole_index_pipeline_completed": False,
    })
    print(json.dumps({"reading_units": len(scopes), "source_downloads_verified": len(acquisition),
                      "tutorial_identities_verified": len(upstream), "probes_passed": len(probe["checks"])}))


if __name__ == "__main__":
    main()
