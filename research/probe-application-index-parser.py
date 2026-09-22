"""Finite authored probes of parser source maps; not the future Lab87 pipeline."""
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import unicodedata

import markdown_it
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".references/application-index-sources/parser-source/markdown_it"
INSTALLED = Path(markdown_it.__file__).parent


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def main():
    parser = MarkdownIt("commonmark", {"html": False}).enable("table")
    inputs = [
        ("P01", "CRLF行号", "# C01\r\n\r\n学习率0.25。\r\n"),
        ("P02", "单独CR", "# C01\r\r学习率0.25。\r"),
        ("P03", "码点与UTF8字节", "中A🙂e\u0301。\n"),
        ("P04", "围栏内的标题标记", "```text\n# 不是标题\n```\n\n# 真标题\n"),
        ("P05", "未闭合围栏", "```text\n# 仍是代码\n"),
        ("P06", "四空格缩进", "    # 缩进代码\n"),
        ("P07", "井号后没有空白", "#C01\n"),
        ("P08", "正常表格", "| 参数 | 值 |\n| --- | --- |\n| 学习率 | 0.25 |\n"),
        ("P09", "转义管道符", "| 项 | 值 |\n| --- | --- |\n| 甲\\|乙 | 1 |\n"),
        ("P10", "不齐表格行", "| 项 | 值 |\n| --- | --- |\n| 甲 |\n| 乙 | 2 | 额外字段 |\n"),
        ("P11", "NUL规范化", "前\u0000后\n"),
        ("P12", "U2028不是CommonMark换行", "甲\u2028乙\n"),
        ("P13", "同名标题不同位置", "## 记录\n\n第一段。\n\n## 记录\n\n第二段。\n"),
        ("P14", "tab缩进", "\t# 缩进代码\n"),
        ("P15", "文件末尾没有LF", "没有尾换行"),
        ("P16", "行内标记与内容", "**值**是`0.25`。\n"),
        ("P17", "HTML作为文字", "<script>example()</script>\n"),
    ]
    records = []
    for key, label, source in inputs:
        normalized = source.replace("\r\n", "\n").replace("\r", "\n").replace("\0", "\ufffd")
        boundaries = [0] + [i + 1 for i, char in enumerate(normalized) if char == "\n"]
        boundaries.append(len(normalized))  # EOF bound, including sources without final LF
        tokens = parser.parse(source)
        mapped = []
        for index, token in enumerate(tokens):
            if token.map is not None:
                begin, end = token.map
                assert 0 <= begin <= end < len(boundaries)
                mapped.append({"token_index": index, "type": token.type, "line_map": token.map,
                               "normalized_codepoint_span": [boundaries[begin], boundaries[end]],
                               "source_slice": normalized[boundaries[begin]:boundaries[end]],
                               "token_content": token.content})
        records.append({"id": key, "label": label, "origin": "authored_probe",
                        "raw_text": source, "raw_utf8_hex": source.encode("utf-8").hex(),
                        "raw_codepoints": len(source), "raw_utf8_bytes": len(source.encode("utf-8")),
                        "normalized_text": normalized, "mapped_tokens": mapped,
                        "tokens": [token.as_dict() for token in tokens]})
    by_id = {record["id"]: record for record in records}
    checks = []

    def check(label, actual, expected):
        checks.append({"label": label, "actual": actual, "expected": expected, "passed": actual == expected})

    def tokens(key, kind):
        return [token for token in by_id[key]["tokens"] if token["type"] == kind]

    check("CRLF heading map", tokens("P01", "heading_open")[0]["map"], [0, 1])
    check("CRLF paragraph map", tokens("P01", "paragraph_open")[0]["map"], [2, 3])
    check("CR and CRLF normalization", by_id["P02"]["normalized_text"], by_id["P01"]["normalized_text"])
    check("codepoints include combining mark", by_id["P03"]["raw_codepoints"], 7)
    check("UTF8 byte count", by_id["P03"]["raw_utf8_bytes"], 15)
    check("fence preserves interior heading as code", tokens("P04", "fence")[0]["content"], "# 不是标题\n")
    check("only real heading outside fence", [t["map"] for t in tokens("P04", "heading_open")], [[4, 5]])
    check("unclosed fence accepted to EOF", tokens("P05", "fence")[0]["map"], [0, 2])
    check("four spaces form code", [t["type"] for t in by_id["P06"]["tokens"]], ["code_block"])
    check("hash without space not heading", len(tokens("P07", "heading_open")), 0)
    check("table includes header delimiter and body", tokens("P08", "table_open")[0]["map"], [0, 3])
    check("escaped pipe changes inline content", tokens("P09", "inline")[2]["content"], "甲|乙")
    check("short row gets empty cell", tokens("P10", "inline")[3]["content"], "")
    check("extra table cell not represented", "额外字段" in [t["content"] for t in tokens("P10", "inline")], False)
    check("NUL replaced by parser", tokens("P11", "inline")[0]["content"], "前\ufffd后")
    check("U2028 doesn't create source line", tokens("P12", "paragraph_open")[0]["map"], [0, 1])
    check("str.splitlines uses a different line definition", len(by_id["P12"]["normalized_text"].splitlines()), 2)
    check("duplicate heading names retain two positions", [t["map"] for t in tokens("P13", "heading_open")], [[0, 1], [4, 5]])
    check("tab indent forms code", [t["type"] for t in by_id["P14"]["tokens"]], ["code_block"])
    check("EOF bound without final LF", tokens("P15", "paragraph_open")[0]["map"], [0, 1])
    check("inline children lack character maps", all(t["map"] is None for t in tokens("P16", "inline")[0]["children"]), True)
    check("HTML block disabled", len(tokens("P17", "html_block")), 0)
    unicode = {
        "decomposed": "e\u0301", "composed": unicodedata.normalize("NFC", "e\u0301"),
        "length_before": len("e\u0301"), "length_after_nfc": len(unicodedata.normalize("NFC", "e\u0301")),
    }
    try:
        bytes.fromhex("eda080").decode("utf-8", errors="strict")
        unicode["encoded_surrogate_rejected"] = False
    except UnicodeDecodeError as exc:
        unicode["encoded_surrogate_rejected"] = True
        unicode["encoded_surrogate_error"] = str(exc)
    check("strict UTF8 rejects encoded surrogate", unicode["encoded_surrogate_rejected"], True)
    files = []
    for relative in ("main.py", "token.py", "parser_block.py", "rules_core/normalize.py",
                     "rules_block/state_block.py", "rules_block/heading.py",
                     "rules_block/fence.py", "rules_block/paragraph.py", "rules_block/table.py",
                     "presets/commonmark.py"):
        assert (SOURCE / relative).read_bytes() == (INSTALLED / relative).read_bytes()
        files.append(identity(SOURCE / relative))
    report = {
        "all_passed": all(check["passed"] for check in checks),
        "scope": "17 authored parser inputs and 23 focused source-map/Unicode checks, with actual full token trees. Not Lab87 indexing, ranking, embeddings, model calls or full CommonMark/GFM conformance.",
        "python": platform.python_version(), "unicodedata_version": unicodedata.unidata_version,
        "markdown_it_py": importlib.metadata.version("markdown-it-py"), "mdurl": importlib.metadata.version("mdurl"),
        "configuration": {"preset": "commonmark", "html": False, "enabled": ["table"]},
        "checks": checks, "records": records, "unicode": unicode, "wheel_installed_source_identity": files,
    }
    with (ROOT / "research/application-index-parser-probe-v1.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"all_passed": report["all_passed"], "inputs": len(inputs), "checks": len(checks),
                      "source_files_verified": len(files), "failed": [c for c in checks if not c["passed"]]}, ensure_ascii=False))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
