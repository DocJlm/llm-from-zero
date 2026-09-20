"""Record completed human/model reading; file hashing is not itself reading."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MAIN_OBSERVATIONS = {
    "README.md": "论文任务、模型/数据入口、明确与历史依赖绑定；不把当前README当全部原始运行命令。",
    "ADAPTIVE_PRETRAINING.md": "GPU DAPT max_steps12500/TAPT100epochs示例；多数优化器默认值未覆盖为论文值。",
    "DATA_SELECTION.md": "world合并、VAMPIRE训练、分片表示、索引查询；示例dev是train子集，选集不是运行时RAG。",
    "environment.yml": "Python3.7、pytorch-transformers1.2.0、transformers2.4.1及AllenNLP固定提交；未安装。",
    "environments/datasets.py": "RCT配置180040旁证表2疑点；Hyper500与原表515不同，配置数不等于数据计数。",
    "environments/hyperparameters.py": "SMALL/MINI/BIG分类epoch与调度差别，不能统一当TAPT100epochs。",
    "training_config/classifier.jsonnet": "分类train/dev/test、种子、CLS/tanh与监督目标；max512须与文档长度联系。",
    "search_space/classifier.jsonnet": "分类搜索参数与预训练参数分开；没有全部历史搜索日志。",
    "scripts/train.py": "多个seed入口、指标选择、train_throttle，默认随机seed并非冻结实验seed全集。",
    "scripts/run_language_modeling.py": "动态MLM同位置标签/80-10-10、特殊与PAD不计loss、缺显式attention mask、batch均值eval与旧默认优化设置。",
    "scripts/tapt_selection/build_index.py": "L2归一化后inner-product索引；row到id映射与候选文件身份必须保留。",
    "scripts/tapt_selection/query_index.py": "查询也归一化；按文本全局去重，reorder模式另加所有剩余文档。",
    "scripts/tapt_selection/run_vampire.py": "实际activation0-20*activation1+theta；该分支不调用所建ScalarMix。",
    "scripts/tapt_selection/pretokenize.py": "spaCy/scispaCy/transformer/自训分词分支及JSON布局各异，非一个统一token计数。",
    "scripts/tapt_selection/train_tokenizer.py": "可选BPE/BBPE/CharBPE/WordPiece并保存config；不意味着更换RoBERTa词表。",
    "scripts/tapt_selection/convert_pytorch_to_memmap.py": "embedding和ids都写float32 memmap，随后删输入tensor文件；仅读未执行。",
    "scripts/tapt_selection/run_vampire_parallel.sh": "旧集群固定路径与batch64分片命令，非现成跨机器复现脚本。",
    "scripts/vocab_overlap.py": "min_df3停用词过滤与Jaccard；没有paper前10K截断，不能称精确复现图2。",
    "dont_stop_pretraining/data/dataset_readers/text_classification_json_reader_with_sampling.py": "逐行text/label与可选reservoir；randint上界最小反例不归因于原论文RCT500。",
    "dont_stop_pretraining/models/basic_classifier_with_f1.py": "监督CE、每类别F1再平均为macro，与paper Chem/RCT micro口径需具体命令。",
    "dont_stop_pretraining/modules/seq2vec_encoders/cls_pooler.py": "第0位置表示及维度；当前实例分类不能证明原RCT联合分句实现。",
    "mlm_study/README.md": "HF/Fairseq转换评价入口和采样提示；其指向实现没有随README自动计已读。",
}
TPU_OBSERVATIONS = {
    "README.md": "RoBERTa/BERT TPU及预生成数据命令，模型/依赖未下载执行，非逐论文实验冻结配置。",
    "LICENSE": "201行完整Apache-2.0；修改与来源义务，不能扩及其他仓库/数据。",
    "requirements.txt": "旧依赖入口，未安装；不能自动对应现代transformers语义。",
    "pretrain.py": "XLA/累积/AdamW/调度、显式inputmask、预生成dataset；保存权重并非完整状态续训。",
    "utils.py": "原位MLM标签旧-1忽略值、epoch模数据epoch循环、训练seed不绑定预处理随机数。",
    "pytorch_transformers_lm_finetuning/pregenerate_training_data.py": "BERT派生目标数量取整/cap、## wholeword与literal MASK；旧NSP字段不等于训练NSP损失。",
}


def verified(entry):
    raw = (ROOT / entry["path"]).read_bytes()
    assert len(raw) == entry["bytes"]
    assert hashlib.sha256(raw).hexdigest() == entry["sha256"]
    if "git_blob_sha1" in entry:
        assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == entry["git_blob_sha1"]
    return raw


def main():
    rows = []
    for slug, observations in [("source", MAIN_OBSERVATIONS), ("tpu", TPU_OBSERVATIONS)]:
        acquisition = json.loads((ROOT / f"research/manifests/domain-adaptation-primary-{slug}-acquisition.json").read_text(encoding="utf-8"))
        files = [entry for entry in acquisition["files"] if "lines" in entry]
        assert len(files) == len(observations)
        for entry in files:
            raw = verified(entry)
            relative = entry["path"].split(acquisition["commit"] + "/", 1)[1]
            assert len(raw.decode("utf-8").splitlines()) == entry["lines"]
            rows.append({**entry, "reading_status": "read_full_file", "read_line_ranges": [[1, entry["lines"]]],
                         "observation": observations[relative], "group": slug,
                         "relative_path": relative, "executed": False})
    acquisition = json.loads((ROOT / "research/manifests/domain-adaptation-primary-acquisition.json").read_text(encoding="utf-8"))
    paper = acquisition["paper"]
    verified(paper["pdf"])
    images_read = [1, 3, 4, 5, 6, 7, 8, 9, 14, 16, 17, 18, 19]
    pages = []
    for page in paper["pages"]:
        verified(page["text"])
        verified(page["image"])
        pages.append({**page, "text_reading": "full_page_including_appendix_or_references",
                      "visual_reading": "whole_page_read" if page["physical_page"] in images_read else "rendered_not_visually_read"})
    result = {"schema": "domain-adaptation-primary-reading-v1", "reader": "/root/olmo_lab_review",
              "date": "2026-09-20", "paper": {"identity": paper["pdf"], "pages": pages,
              "text_pages_read": 19, "visual_pages_read": images_read, "figures_read": [1, 2, 3],
              "tables_read": list(range(1, 22))}, "source_files": rows,
              "source_file_count": len(rows), "source_lines_read": sum(r["lines"] for r in rows),
              "limits": ["Only selected 28 files, not whole repositories or dependency code.",
                         "No upstream training/code executed, no weights or corpora downloaded.",
                         "Acquisition manifests retain their historical acquired-only status.",
                         "Referenced papers in bibliography not counted as read."]}
    output = ROOT / "research/manifests/domain-adaptation-primary-reading.json"
    encoded = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if output.exists():
        assert output.read_bytes() == encoded, "Refuse replacing different completed reading manifest"
    else:
        output.write_bytes(encoded)
    lines = ["# 官方文本逐文件阅读台账", "", "全部范围为实际全文；SHA 是原字节身份。获取时的 acquired_only 状态保留在旧获取清单，下面单独记录完成阅读。", "",
             "|仓库|文件|实际行范围|SHA256|具体观察|", "|---|---|---|---|---|"]
    for row in rows:
        lines.append(f"|{row['group']}|`{row['relative_path']}`|1–{row['lines']}|`{row['sha256']}`|{row['observation']}|")
    lines.extend(["", f"合计 {len(rows)} 文件、{result['source_lines_read']} 行；引用的依赖和未获取文件不计入。", ""])
    output_table = ROOT / "research/reading/domain-adaptation-primary-source-ledger.md"
    table_encoded = "\n".join(lines).encode("utf-8")
    if output_table.exists():
        assert output_table.read_bytes() == table_encoded
    else:
        output_table.write_bytes(table_encoded)
    print(json.dumps({"source_files": len(rows), "source_lines_read": result["source_lines_read"], "text_pages": 19, "visual_pages": len(images_read)}))


if __name__ == "__main__":
    main()
