"""Design-time counts, coverage and identity ledger; no model forward/training."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "research/reading"


def identity(relative, scope, observation):
    path = ROOT / relative
    raw = path.read_bytes()
    item = {"path": relative, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            "actual_scope": scope, "observation": observation}
    if path.suffix != ".pt":
        item["file_line_count"] = len(raw.decode("utf-8").splitlines())
    return item


def main():
    data = json.loads((READING / "sft-training-design-data.json").read_text(encoding="utf-8"))
    vocabulary = json.loads((READING / "sft-training-design-vocabulary.json").read_text(encoding="utf-8"))
    config = json.loads((READING / "sft-training-design-config.json").read_text(encoding="utf-8"))
    known = set(vocabulary)
    answers = []
    for row in data["examples"]:
        prefix_length = 1  # BOS
        for i, message in enumerate(row["messages"]):
            prefix_length += 1  # role header, before content
            if message["role"] == "assistant":
                text = message["content"]
                unknown_positions = [j for j, c in enumerate(text) if c not in known]
                cap = min(config["generation"]["max_new_tokens"], 33 - prefix_length)
                assert 1 <= prefix_length <= 32
                assert len(text) + 1 <= cap, (row["id"], i, len(text), cap)
                answers.append({"example": row["id"], "split": row["split"], "assistant_message_index": i,
                                "gold_prefix_length": prefix_length, "generation_cap": cap,
                                "gold_content_characters": len(text), "gold_with_EOT_tokens": len(text) + 1,
                                "unknown_answer_positions": unknown_positions,
                                "fully_encodable": not unknown_positions})
            prefix_length += len(message["content"]) + 1  # content then EOT
        assert prefix_length <= 33
    coverage = {}
    for split in ["train", "validation", "test"]:
        group = [a for a in answers if a["split"] == split]
        total_chars = sum(a["gold_content_characters"] for a in group)
        unknown_chars = sum(len(a["unknown_answer_positions"]) for a in group)
        encodable = sum(a["fully_encodable"] for a in group)
        coverage[split] = {"answer_turns": len(group), "answer_content_characters": total_chars,
                           "known_content_characters": total_chars - unknown_chars,
                           "character_position_coverage": (total_chars - unknown_chars) / total_chars,
                           "fully_encodable_answers": encodable,
                           "raw_string_EM_upper_bound_from_vocabulary_only": encodable / len(group),
                           "min_generation_cap": min(a["generation_cap"] for a in group),
                           "max_gold_answer_plus_EOT": max(a["gold_with_EOT_tokens"] for a in group)}
    sources = [
        identity("labs/28-transformer-block/decoder.py", "full file", "Config/TinyDecoder CPU float64, context32可配置；因果mask、外部shift、无padding专用mask。"),
        identity("labs/28-transformer-block/README.md", "full file", "原创decoder初始化与无训练能力边界，24项旧检查仅由README确认，不重跑。"),
        identity("labs/30-first-lm-training/train.py", "full lines1-556", "完整数据/字表/外部shift/右PAD/BatchStream/AdamW/eval/checkpoint/restore/CLI接口。"),
        identity("labs/30-first-lm-training/README.md", "full file", "44,608参数/283词表/step60与完整last区别；原200步结果及已有检查范围。"),
        identity("labs/30-first-lm-training/data/README.md", "full file", "旧24篇16/4/4划分与有损UNK的旧域探针边界。"),
        identity("labs/30-first-lm-training/data/notes.jsonl", "full24 records", "逐条读原创旧笔记，不重新换名为新heldout；新的问答另写。"),
        identity("labs/30-first-lm-training/requirements.txt", "full file", "torch2.8.0+cpu，无新依赖计划。"),
        identity("labs/30-first-lm-training/outputs/formal-20260920/vocabulary.json", "full283 entries", "原行序保持，PAD0/UNK1/BOS2/EOS3；不会按新全集重排。"),
        identity("labs/30-first-lm-training/outputs/formal-20260920/sha256.json", "full7 entries", "best权重、原词表/报告等固定字节身份。"),
        identity("labs/30-first-lm-training/outputs/formal-20260920/best-for-generation.pt", "weights_only load: keys/config/identity/vocab/step/all tensor shapes+numel; no forward", "lab30-inference-v1 step60，无optimizer和sampler；新SFT fresh optimizer。"),
        identity("labs/30-first-lm-training/outputs/formal-20260920/report.json", "selected/config/model_config/parameters/environment/identity/scope/resume summary; other huge arrays not full manual reading", "已有selected60与旧指标是既有结果，本次没有复跑或新测试。"),
        identity("labs/30-first-lm-training/verify_saved_run.py", "lines1-84 plus def-name index only", "函数式manual_forward与独立目标/NLL可作接口参考；verify主体未全文读，未运行。"),
        identity("labs/30-first-lm-training/check_examples.py", "26 test method names only + README scope", "知道已有检查主题，不能称26测试已由本次阅读/执行。"),
        identity("docs/zh-cn/course/07-first-training/from-documents-to-training.md", "full file including6exercises", "保持第701的外部shift、旧词表/新行代价、完整续训说明一致。"),
        identity("docs/zh-cn/course/07-first-training/reading-training-results.md", "full file including6exercises", "保持第702的目标NLL、固定选模、坏生成与测试边界；不复制原结果当SFT结果。"),
        identity("research/reading/sft-drafts/chat-templates-and-labels.md", "full revised candidate364lines", "两轮assistant正文/EOT全评分、用户梯度路径、一次shift、右PAD、Qwenmask完整参数。"),
        identity("research/reading/sft-drafts/chat-templates-and-labels-before-review.md", "deduplicated common text against fully read revised version + entire two-hunk diff", "旧版缺完整mask调用与练习1第二轮约定；不重复把共同正文算两篇新阅读。"),
        identity("research/reading/sft-template-root-revision.json", "full file", "已修稿d70284...与旧稿fe6103...，新增调用26 0，未重跑所有上游probe。"),
        identity("research/reading/sft-template-review-independent.md", "full file", "审读者实际Qwen/梯度检查供已有证据继承，不冒称自己的原文阅读/实测。"),
        identity("research/curriculum-adaptation.md", "full file", "1003/1010与第7/8编衔接，LoRA/QLoRA留Lab53。"),
    ]
    result = {"schema": "sft-training-design-protocol-audit-v1", "status": "design_only_no_training",
              "coverage": coverage, "answer_prefix_records": answers,
              "all_gold_answers_plus_EOT_fit_generation_cap": True,
              "planned_repetitions": 40,
              "planned_input_presentations_per_branch": 526 * 40,
              "planned_target_presentations": {"full_sequence": 526 * 40, "assistant_only": 165 * 40},
              "unigram_assistant_training_count": 165, "unigram_addone_denominator": 165 + 325,
              "EOT_count_train_assistant_per_pass": 36,
              "sources_read_or_inspected": sources,
              "design_revision_history": ["Before any data artifact or SFT: first length audit rejected tuple two-turn length34; rewrote it as replacement of tuple element binding and retained context32.",
                                          "Before any data artifact or SFT: replaced proposed slice-right validation group because it shared right-boundary principle with training range group.",
                                          "After frozen candidate counts exposed validation/test OOV, kept texts/vocab unchanged and specified separate raw/token EM and coverage metrics."],
              "not_executed": ["No decoder instantiation or model forward", "No optimizer/gradient/SFT", "No heldout NLL or generation", "No old full test suite rerun"]}
    path = READING / "sft-training-design-protocol-audit.json"
    raw = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.exists():
        assert path.read_bytes() == raw, "Refusing changed existing audit"
    else:
        path.write_bytes(raw)
    print(json.dumps({"coverage": coverage, "source_identities": len(sources),
                      "sha256": hashlib.sha256(raw).hexdigest()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
