"""Register bounded page reading and four figures actually viewed after acquisition."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
base = root / ".references/application-sparse-sources"


def identity(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(root).as_posix(), "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


observations = {
    "iir-tokenization.html": (
        "full_web_page_text_read_figures_partial",
        "web全文0–55；英文切词例子的可见文字/alt，中文配图未核完整像素；并非第2章全文。",
        "索引词项可经归一而异于出现实例；中文可用词表/学习分词或字符子串。资料与查询规则需一致，但子串并不保证独立成词后匹配。",
        "turn610view0"),
    "iir-idf.html": (
        "full_web_page_text_and_two_figures_read",
        "web全文0–18，IDF完整公式alt，两张表图另行实际查看；非第6章全文。",
        "CF与DF统计不同；log(N/df)的分母是包含该词的文档数，不能误写为总出现次数；查询未见词须单独处理。",
        "turn610view1"),
    "iir-tf.html": (
        "full_web_page_text_read",
        "web全文0–22；只含本页，不把子小节链接自动算读过。",
        "TF是每个文档内的计数；词袋保留计数但丢掉顺序，不能据同一词袋判两个命题相同。",
        "turn610view2"),
    "iir-inverted.html": (
        "full_web_page_text_and_figure_read",
        "web全文0–46，三组练习题面及图像像素；未声称已解全部上游练习或读第1章全文。",
        "term-docID排序、同文档去重和posting合并后，列表长度给DF；需要TF时必须额外保留次数。",
        "turn611view0"),
    "iir-tfidf.html": (
        "full_web_page_text_and_figure_read",
        "web全文0–39，两个完整公式alt、所有练习题面及词频表图像；未执行上游练习。",
        "TF-IDF明确乘入IDF；改变对数底在这里是固定正比例缩放，不能据此把不同IDF函数也当共同常数。",
        "turn611view1"),
}
units = []
acquired = json.loads((base / "acquisition-iir-basics-v1.json").read_text(encoding="utf-8"))
for row in acquired:
    assert row["status"] == "downloaded_not_read"
    current = identity(root / row["path"])
    assert current["sha256"] == row["sha256"]
    status, scope, observation, evidence = observations[row["name"]]
    units.append({**current, "url": row["url"], "status": status, "scope": scope,
                  "observation": observation, "web_evidence": evidence,
                  "fixed_text_view": identity((root / row["path"]).with_suffix(".txt"))})
figure_notes = {
    "img54.png": "原像素图从term/docID排序到字典/倒排；图内印刷1.3，网页跳转标签1.4，不把两种标签当不同内容。",
    "img403.png": "try与insurance的CF接近而DF明显不同；这是原书语料示例，不是本书实验结果。",
    "img405.png": "Reuters示例DF/IDF表；图内印刷6.3与网页6.8标签不同；未重新运行该语料。",
    "img409.png": "三文档四词TF表与练习对应，图像补足截断alt；本章使用另一份原创课程语料。",
}
figures = json.loads((base / "acquisition-iir-figures-v1.json").read_text(encoding="utf-8"))
for row in figures:
    current = identity(root / row["path"])
    assert current["sha256"] == row["sha256"]
    units.append({**current, "url": row["url"], "status": "pixels_personally_viewed",
                  "observation": figure_notes[row["url"].split("/")[-1]]})
result = {"date": "2026-10-05", "reviewer": "root", "units": units,
          "no_full_book_or_chapter_claim": True,
          "remaining_visual_scope": "Tokenization中文图2.3/2.4未完整核像素，不以其内容支撑本章原创切词例子。",
          "use": "补齐1506词项分析、TF/DF与倒排的基础说明；不复刻上游例子。",
          "no_retriever_execution": True}
target = root / "research/reading/application-sparse-iir-basics-ledger.json"
with target.open("xb") as stream:
    stream.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
manifest = {"date": "2026-10-05", "primary_pages": [
    {k: row[k] for k in ["url", "path", "bytes", "sha256"]} for row in acquired],
    "figures": [{k: row[k] for k in ["url", "path", "bytes", "sha256"]} for row in figures],
    "reading_ledger": identity(target)}
with (root / "research/manifests/application-sparse-iir-basics.json").open("xb") as stream:
    stream.write((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(json.dumps({"pages_text_read": len(acquired), "figures_viewed": len(figures),
                  "ledger": identity(target)}, ensure_ascii=False))
