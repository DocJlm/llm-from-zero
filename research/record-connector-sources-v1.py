"""Record completed human/model reading and verify saved evidence; never infer reading from hashes."""
from __future__ import annotations

import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def identity(path):
    p = ROOT / path
    data = p.read_bytes()
    return {"path": p.relative_to(ROOT).as_posix(), "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest()}


def verify(record, base=""):
    p = (Path(base) / record["path"]).as_posix()
    actual = identity(p)
    assert (actual["bytes"], actual["sha256"]) == (record["bytes"], record["sha256"]), p
    return actual


def identities_in(value):
    if isinstance(value, dict):
        if {"path", "bytes", "sha256"} <= value.keys():
            yield value
        else:
            for item in value.values():
                yield from identities_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from identities_in(item)


def write_new(path, value):
    with (ROOT / path).open("x", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


PAPER_OUT = "research/reading/multimodal-llava15-paper-v1-ledger.json"
SOURCE_OUT = "research/reading/multimodal-connector-sources-v1-ledger.json"
ACCEPT_OUT = "research/connector-source-and-processor-acceptance-v1.json"
for destination in (PAPER_OUT, SOURCE_OUT, ACCEPT_OUT):
    assert not (ROOT / destination).exists(), f"Refuse existing output: {destination}"

manifest_paths = [
    "research/manifests/multimodal-llava15-primary-v1.json",
    "research/manifests/multimodal-connector-model-intake-v1.json",
    "research/manifests/multimodal-connector-source-v1.json",
    "research/manifests/multimodal-connector-chat-template-helper-v1.json",
]
paper, model, source, helper = [read(p) for p in manifest_paths]
verified = {}
for manifest in (paper, model, source, helper):
    for record in identities_in(manifest):
        actual = verify(record)
        verified[actual["path"]] = actual

# These observations record reading already performed in the named tool calls.
# This script does not read papers on behalf of the ledger or promote acquisition statuses.
page_observations = [
    "Figure1约1.2M为558K与665K额外适配样本，不包含CLIP/Vicuna底座预训练；摘要11项SotA主张不等于只评测11项。",
    "Table1区分识别与回答格式；1b图注案例为第一阶段后、第二阶段前，不能和完整指令模型结果混用。",
    "Table2将格式、MLP、分辨率、数据等逐步叠加；1323.8含格式条件，MLP的独立相邻比较为1323.8至1355.2。",
    "Figure2切块HD与标准336不同；tile不是14×14 patch，去padding、行结束与全局缩略图均须注明条件。",
    "Table3/4按任务分母与星号训练可见性读；HD多列降低，SEED视频只取中间帧，不证明时序理解。",
    "Table5/6反问及结构化案例读完；JSON格式不保证字段事实，未编号global-context表只支持对应三列对照。",
    "Figure3/4相对各任务最佳变体归一化，不是原始准确率；63.6减56.7为6.9个百分点，不照抄7.3。",
    "50%数据的98%性能不是98%正确率；长回答幻觉、领域与多图限制仍在，改善并非完全消除。",
    "附录A.1与Table7/8；六格含1×6形状，不能把672×448当任意边长上限；665K会话含文字数据。",
    "数据合并/扩增与Table9/10；两阶段batch256/128、lr1e-3/2e-5、ZeRO2/3；作者时间不是本地实测。",
    "Table11完整旅行写作例；按用户要求创作的旅途叙述不是由图片证实的经历。",
    "Figure5英文及西班牙/日语/韩语与作者英文译文从原分辨率页图实际阅读；提取文本只有图注，韩语有作者标红错误。",
    "Table12绘图提示不是实际生成图；B.2与局限强调组合能力不能外推多图或无幻觉；开始参考条目，非被引全文。",
    "参考文献条目继续，数据、视觉预训练与指令研究的出处分别记录；没有据条目冒称通读这些作品。",
    "读完至第62条参考文献；完整15页范围含正文、附录及条目，62篇被引原作不计新增全文。",
]
pages = []
for i, observation in enumerate(page_observations, 1):
    text_record = next(v["identity"] for v in paper["texts"] if v["page"] == i)
    image_record = next(v["identity"] for v in paper["images"] if v["page"] == i)
    tool = "cd701f" if i <= 3 else "beaee0" if i <= 6 else "0b59da" if i <= 10 else "612829"
    pages.append({"page": i, "text": text_record, "page_image": image_record,
                  "text_read_tool": tool, "full_page_image_viewed": True,
                  "image_evidence": "previous tool view_image outputs, all15 pages at original resolution",
                  "status": "full_page_read_text_and_image", "observation": observation})
paper_ledger = {
    "date": "2026-10-13", "status": "15_pages_full_read_including_appendix_and_reference_entries",
    "publication": paper["publication"], "pdf": paper["pdf"], "pages": pages,
    "figures_read": list(range(1, 6)), "tables_read": list(range(1, 13)),
    "additional_table": "page6 unnumbered global-context ablation",
    "reference_entries_read": 62, "cited_works_full_read_added": 0,
    "notes": identity("research/reading/multimodal-llava15-paper-v1.md"),
    "acquisition_manifest": identity(manifest_paths[0]),
    "acquisition_manifest_preserved": True, "unique_datawhale_full_reads_added": 0,
}

author_observations = {
    "pyproject.toml": ("c8984e", "torch2.0.1/Transformers4.31等历史声明；未安装作者运行栈，也不把旧依赖当当前执行版本。"),
    "llava/constants.py": ("c8984e", "IMAGE_TOKEN_INDEX=-200与IGNORE_INDEX=-100不同；哨兵不是普通词表token。"),
    "llava/model/multimodal_projector/builder.py": ("c8984e", "mlp2x_gelu是两层带bias线性层及中间GELU，逐位置改宽度而不压缩视觉序列。"),
    "llava/model/multimodal_encoder/builder.py": ("c8984e", "视觉塔按配置名选择CLIP包装；builder选择不是底座权重已经下载或执行。"),
    "llava/model/multimodal_encoder/clip_encoder.py": ("c8984e", "视觉参数requires_gradFalse且forward no_grad；选-2、patch策略去CLS，投影在塔外保留梯度。"),
    "scripts/v1_5/pretrain.sh": ("c8984e", "13B/558K/plain/adapter-only，batch256 lr1e-3 ZeRO2；im_start/end与im_patch关闭。"),
    "scripts/v1_5/finetune.sh": ("c8984e", "13B/665K/v1/pad，batch128 lr2e-5 ZeRO3；未指定仅训练projector。"),
    "scripts/zero2.json": ("c8984e", "stage2配置与pretrain命令对应；auto字段由训练器解析，未运行分布式任务。"),
    "scripts/zero3.json": ("c8984e", "stage3配置和保存聚合项属于作者训练路径，不能只据JSON推每卡显存。"),
    "llava/mm_utils.py": ("875d49", "pad背景由image_mean*255取整；tokenizer_image_token插入-200，保留BOS边界逻辑。"),
    "llava/model/llava_arch.py": ("875d49", "视觉向量替换哨兵，视觉labels=-100；纯文字dummy零长切片非语义黑图，变长labelsNone分支有静态疑点未执行。"),
    "llava/model/language_model/llava_llama.py": ("875d49", "包装准备图文embedding并在因果loss shift一次；不要把旧包装输入合同与HF原生32000占位混用。"),
    "llava/conversation.py": ("49aaac", "v1固定system和USER/ASSISTANT，空格及</s>交替；不同separator/style不可同一分词掩码通用。"),
}
train_ranges = [[1, 120], [177, 321], [406, 485], [554, 751], [754, 950]]
old_ledger_path = "research/reading/multimodal-llava-code-v1-ledger.json"
old_license = next(v for v in read(old_ledger_path)["files"]
                   if v["repository"] == "llava" and v["identity"]["path"].endswith("/LICENSE"))
assert old_license["ranges_read"] == [[1, 201]]
verify(old_license["identity"])
author_entries = []
for entry in source["author"]:
    name, lines = entry["name"], entry["lines"]
    record = {"repository": "haotian-liu/LLaVA", "commit": source["author_commit"],
              "file": name, "identity": entry["request"]["identity"],
              "url": entry["request"]["url"], "line_count": lines}
    if name == "LICENSE":
        assert record["identity"]["sha256"] == old_license["identity"]["sha256"]
        record.update(status="mapped_previous_full_read", ranges_read=[[1, 201]], new_read_lines=0,
                      tools=["93c352", "08a7d8"], previous_ledger=identity(old_ledger_path),
                      previous_identity=old_license["identity"],
                      observation="Apache LICENSE201行与已读原始LLaVA字节一致，映射复用；代码许可不泛化为权重/数据许可。")
    elif name == "llava/train/train.py":
        record.update(status="partial_file_read", ranges_read=train_ranges, new_read_lines=740,
                      tools=["b3acd9", "3db0ad"],
                      observation="读配置、plain/v1掩码、数据/右padding和训练冻结选段；v1长度不匹配整例忽略，原始2048截断在图像展开之前；其余210行未读。")
    else:
        tool, observation = author_observations[name]
        record.update(status="full_file_read", ranges_read=[[1, lines]], new_read_lines=lines,
                      tools=[tool], observation=observation)
    author_entries.append(record)

hf_observations = {
    "models/llava/configuration_llava.py": ("4962de", "视觉336/14、默认CLS策略和image_token_index，内嵌Llama配置的缺省值需按固定版本补全。"),
    "models/llava/processing_llava.py": ("4962de", "按像素尺寸/patch14展开视觉标记为576，文本截断检查不替代每例图片数量校验。"),
    "models/llava/modeling_llava.py": ("02657d", "原生GELU投影与masked_scatter，拼接后特征二维；未自动freeze视觉塔，prefill后不重复传pixels。"),
    "models/llama/configuration_llama.py": ("efadb4", "固定Llama缺省宽4096、中间11008、32层、32头/KV32；实例化Config不构造模型。"),
    "models/llama/tokenization_llama_fast.py": ("efadb4", "BOS/EOS后处理与legacy行为受版本约束；现有tokenizer.json路径不需要执行作者慢分词器。"),
    "loss/loss_utils.py": ("efadb4", "ForCausalLMLoss右补忽略位后labels[...,1:]，float logits；指定num_items时用sum/分母，不能双shift。"),
    "models/llama/modeling_llama.py": ("094a93", "因果注意力、RoPE、RMSNorm、cache路径；部分运算转float32，不能声称全流程float64数学。"),
}
processing_ranges = [[499, 535], [1205, 1333], [1528, 1740], [1760, 1775]]
hf_entries = []
for entry in source["hf"]:
    name, lines = entry["name"], entry["lines"]
    assert entry["installed"]["sha256"] == entry["upstream"]["identity"]["sha256"]
    record = {"repository": "huggingface/transformers", "commit": source["transformers_commit"],
              "version": "4.57.3", "file": name, "identity": entry["upstream"]["identity"],
              "installed_identity": entry["installed"], "url": entry["upstream"]["url"], "line_count": lines}
    if name == "processing_utils.py":
        record.update(status="partial_file_read", ranges_read=processing_ranges, new_read_lines=395,
                      tools=["6188d2"],
                      observation="选读processor组装、chat template/tokenization与special-token检查；assistant范围先于图片展开，bisect_left起点覆盖检查可跳过跨空格token；其余未读。")
    else:
        tool, observation = hf_observations[name]
        record.update(status="full_file_read", ranges_read=[[1, lines]], new_read_lines=lines,
                      tools=[tool], observation=observation)
    hf_entries.append(record)
hf_entries.append({"repository": "huggingface/transformers", "commit": helper["commit"],
                   "version": "4.57.3", "file": helper["name"], "identity": helper["upstream"]["identity"],
                   "installed_identity": helper["installed"], "url": helper["upstream"]["url"],
                   "line_count": 565, "ranges_read": [[374, 565]], "new_read_lines": 192,
                   "status": "partial_file_read", "tools": ["006f92"],
                   "observation": "generation扩展记录渲染字符区间，模板追加空格也在跟踪区间；只读374–565，未把整个helper标全文。"})

metadata_observations = {
    "README.md": "模型卡含复制13B说明及旧论文/150K标签，不能当完整谱系；缺逗号/等号和固定[2:]裁输出示例未执行。",
    "config.json": "视觉1024、24层16头、336/14、取-2；GELU投影，textvocab32064/maxpos4096，配置不等于权重内容校验。",
    "generation_config.json": "BOS/EOS/pad生成默认与tokenizer/模型配置分开记录，实际生成仍未执行。",
    "processor_config.json": "patch14、default特征、额外CLS数量用于计算576位置；显式按此配置构造processor。",
    "preprocessor_config.json": "短边336、中心裁剪、rescale/normalize，和作者pad不是等价几何处理。",
    "tokenizer_config.json": "left padding、BOS开启/EOS关闭、legacyfalse；巨大model_max_length是占位而非有效上下文。",
    "special_tokens_map.json": "image=32000与pad=32001外，BOS/EOS/unk身份需区分；监督不能把所有special token一概当答案。",
    "added_tokens.json": "image/pad追加两项；基础32000加到32002，模型32064行不应擅自resize。",
    "chat_template.jinja": "每message先图片再文字，assistant generation多加一个空格、不自动EOS；多轮边界需要专门检查。",
    "chat_template.json": "JSON解码后的模板与jinja文本完全相同；双格式不是两个不同prompt协议。",
}
metadata_entries = []
for entry in model["files"]:
    name = entry["name"]
    record = {"repository": model["repository"], "revision": model["revision"],
              "file": name, "identity": entry["identity"], "url": entry["url"]}
    if name in metadata_observations:
        lines = len((ROOT / entry["identity"]["path"]).read_text("utf-8").splitlines())
        record.update(status="full_file_read", line_count=lines, ranges_read=[[1, lines]],
                      new_read_lines=lines, tools=["044082"], observation=metadata_observations[name])
    elif name == "tokenizer.json":
        record.update(status="structural_inspection_only", new_read_lines=0, tools=["97ba38"],
                      observation="仅核BPE vocab32000、merges61249、5 added-token记录和normalizer/decoder/postprocessor结构，未逐条读词表。")
    elif name == "model.safetensors.index.json":
        record.update(status="structural_inspection_only", new_read_lines=0, tools=["97ba38"],
                      observation="核686tensor键、三分片映射、4个projector键与payload总量；未逐行全文或读取张量payload。")
    else:
        assert name == "tokenizer.model"
        record.update(status="binary_identity_verified_not_read", new_read_lines=0,
                      observation="二进制仅采集校验，未解析正文；本轮运行使用fast tokenizer.json。")
    metadata_entries.append(record)

for entry in author_entries + hf_entries + metadata_entries:
    if "ranges_read" in entry:
        n = sum(b - a + 1 for a, b in entry["ranges_read"])
        assert all(1 <= a <= b <= entry["line_count"] for a, b in entry["ranges_read"])
        if entry["status"] != "mapped_previous_full_read":
            assert n == entry["new_read_lines"]
assert sum(v["new_read_lines"] for v in author_entries) == 1925
assert sum(v["new_read_lines"] for v in hf_entries) == 2570
assert sum(v["new_read_lines"] for v in metadata_entries) == 338
source_ledger = {
    "date": "2026-10-13", "status": "specified_ranges_read_and_structural_inspections_separately_recorded",
    "author": author_entries, "hf": hf_entries, "model_small_files": metadata_entries,
    "new_read_lines": {"author": 1925, "hf_including_helper": 2570, "metadata_text": 338, "total": 4833},
    "new_full_files": {"author": 13, "hf": 7, "metadata_text": 10},
    "mapped_license_lines_not_new": 201,
    "version_boundary": "historical author commit selected by date; not exact camera-ready experiment commit; fixed HF conversion separately identified",
    "author_code_executed": False, "hf_tokenizer_processor_config_executed": True,
    "pretrained_models_executed": 0, "weights_downloaded": False,
    "unique_datawhale_full_reads_added": 0,
    "notes": identity("research/reading/multimodal-connector-sources-v1.md"),
    "manifests": [identity(p) for p in manifest_paths[1:]],
}

# Verify existing execution evidence without rerunning experiments or changing their claims.
runtime_counts = {}
for folder, count in [("connector-processor-probe-v1", 22),
                      ("connector-assistant-labels-v1", 11),
                      ("connector-assistant-labels-v2", 11)]:
    base = "research/" + folder
    files = read(base + "/manifest.json")["files"]
    assert len(files) == count
    for record in files:
        verify(record, base)
    runtime_counts[folder] = count
probe = read("research/connector-processor-probe-v1/report.json")
v1 = read("research/connector-assistant-labels-v1/report.json")
v2 = read("research/connector-assistant-labels-v2/report.json")
assert len(probe["processor_cases"]) == 8 and len(probe["checks"]) == 9
assert all(probe["checks"].values()) and probe["all_basic_checks_passed"]
assert all(v["actual_selected_text"] == "" for v in probe["assistant_mask_observations"])
assert v1["check_count"] == 73 and all(v["passed"] for v in v1["checks"])
assert next(v for v in v1["cases"] if v["id"] == "two-rounds")["selected_text"] == "A red circle. US It has a circular outline. "
assert v2["check_count"] == len(v2["checks"]) == 90 and all(v["passed"] for v in v2["checks"])
assert v2["passed"] and len(v2["cases"]) == 8 and v2["training_batch_shape"] == [8, 1178]
assert next(v for v in v2["cases"] if v["id"] == "two-rounds")["selected_text"] == "A red circle. It has a circular outline."
assert all(v["processor_actual_nonzero_targets"] == 0 for v in v2["observed_builtin_mask_failures"])
for report in (probe, v1, v2):
    for record in identities_in(report):
        verify(record)
    assert not report["weights_downloaded"] and not report["api_or_gpu_used"]

env_base = "research/connector-processor-environment-v1/"
before, after = read(env_base + "before.json"), read(env_base + "after.json")
assert {k: v for k, v in after.items() if k not in before} == {"pillow": "12.3.0"}
assert all(after[k] == v for k, v in before.items())
env_record = read(env_base + "record.json")
assert env_record["exit_code"] == 0 and env_record["changed_packages"] == {}
assert (ROOT / env_base / "pip-check.txt").read_text("utf-8").strip() == "No broken requirements found."
frozen = read("labs/100-visual-language-connectors/input-freeze.json")
assert len(frozen["files"]) == 78
for record in frozen["files"]:
    verify(record)
assert all(not v["local_downloaded"] for v in model["weights"])
assert sum(v["bytes"] for v in model["weights"]) == 14126946048
for weight in model["weights"]:
    assert not (ROOT / ".references/multimodal-connector/model-intake-v1/model" / weight["name"]).exists()

scripts = ["research/" + name for name in [
    "acquire-llava15-primary-v1.py", "acquire-connector-model-intake-v1.py",
    "acquire-connector-source-v1.py", "prepare-connector-processor-env-v1.py",
    "probe-connector-processor-v1.py", "verify-connector-assistant-labels-v1.py",
    "verify-connector-assistant-labels-v2.py", "record-connector-sources-v1.py",
]]
for path in scripts:
    ast.parse((ROOT / path).read_text("utf-8"), filename=path)

write_new(PAPER_OUT, paper_ledger)
write_new(SOURCE_OUT, source_ledger)
acceptance = {
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "status": "fixed_primary_reading_and_bounded_processor_label_v2_accepted_not_chapter_or_model_acceptance",
    "paper_pages_full_read": 15, "source_new_read_lines": 4833,
    "mapped_license_lines_not_new": 201,
    "acquisition_identities_verified_unique": len(verified),
    "ledgers": [identity(PAPER_OUT), identity(SOURCE_OUT)],
    "manifests": [identity(p) for p in manifest_paths],
    "runtime_manifest_files_verified": runtime_counts,
    "processor_cases": 8, "processor_basic_checks_passed": 9,
    "builtin_assistant_masks": "all zero in observed 0/1/2-image cases; not accepted as training labels",
    "v1_label_policy": {"adopted": False, "narrow_checks_passed": 73,
                        "reason": "two-round selected text contains next USER role fragment US; preserved failed provisional policy",
                        "report": identity("research/connector-assistant-labels-v1/report.json")},
    "v2_label_policy": {"adopted_for_bounded_fixed_template": True, "cases": 8, "checks_passed": 90,
                        "report": identity("research/connector-assistant-labels-v2/report.json")},
    "processor_report": identity("research/connector-processor-probe-v1/report.json"),
    "environment": {"added": {"pillow": "12.3.0"}, "changed_existing": {}, "pip_check_passed": True,
                    "files": [identity(p.relative_to(ROOT).as_posix()) for p in sorted((ROOT / env_base).iterdir()) if p.is_file()]},
    "lab100_frozen_files_preserved": 78,
    "lab100_input_freeze": identity("labs/100-visual-language-connectors/input-freeze.json"),
    "scripts_syntax_checked": [identity(p) for p in scripts],
    "validation_note": identity("research/connector-processor-validation-v1.md"),
    "weights": model["weights"], "weights_total_remote_declared_bytes": 14126946048,
    "weights_downloaded": False, "pretrained_models_executed": 0,
    "author_code_executed": False, "hf_tokenizer_processor_config_executed": True,
    "upstream_library_modified": False, "cloud_gpu_or_api_used": False,
    "unverified": ["full pretrained inference and training", "arbitrary chat templates or tools/audio/video",
                   "author legacy runtime equivalence", "full CPU-to-multiGPU protocol and1604 prose/UI/site acceptance"],
    "unique_datawhale_full_reads_added": 0, "whole_goal": "active; private backup only",
}
write_new(ACCEPT_OUT, acceptance)
print(json.dumps({"accepted_record": identity(ACCEPT_OUT), "verified_acquisition_identities": len(verified),
                  "new_read_lines": 4833, "v2_checks": 90, "v1_adopted": False,
                  "frozen_files_preserved": 78}, ensure_ascii=False))
