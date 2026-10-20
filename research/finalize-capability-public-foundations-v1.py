from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PARENT = "7a8055c147bbd6dff0ec512b113e0a980c11a9d8"
LAB = "labs/122-capability-project/"
V1 = LAB+"results/public-foundations-v1/"
V2 = LAB+"results/public-foundations-v2/"
INTAKE = "research/capability-project-public-intake-v1/"
DEST = "research/capability-project-public-foundations-acceptance-v1.json"
NOTE = "research/reading/capability-project-public-intake-v1.md"


def raw(path):
    return (ROOT/path).read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def obj(path):
    return json.loads(raw(path).decode("utf-8-sig"))


def identity(path):
    return {"path": path, "bytes": len(raw(path)), "sha256": sha(raw(path))}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def new_json(path, value):
    with (ROOT/path).open("xb") as f:
        f.write((json.dumps(value, ensure_ascii=False, indent=2)+"\n").encode())


assert git("rev-parse", "HEAD").decode().strip() == PARENT
assert not (ROOT/DEST).exists() and not (ROOT/NOTE).exists()
first, second = obj(V1+"report.json"), obj(V2+"report.json")
assert first["passed"] and second["passed"]
assert [c["exit_code"] for c in first["commands"]] == [0, 0, 0, 1]
assert [c["exit_code"] for c in second["commands"]] == [0, 0, 1]
assert b"Ran 9 tests" in raw(V1+"checks.stderr") and b"\nOK" in raw(V1+"checks.stderr")
assert b"public prepared output already exists" in raw(V1+"existing-refusal.stderr")
assert b"public prepared output already exists" in raw(V2+"existing-refusal.stderr")
for version in [V1, V2]:
    assert raw(version+"prepare.stderr") == raw(version+"independent.stderr") == b""
for row in obj(V1+"before-execution-sources.json"):
    source = INTAKE+"public-contract-before-wording.json" if row["path"] == LAB+"public-contract-v1.json" else row["path"]
    assert sha(raw(source)) == row["sha256"], row["path"]
for row in obj(V2+"before-execution-sources.json"):
    assert sha(raw(row["path"])) == row["sha256"], row["path"]
decision = obj(INTAKE+"runtime-decision.json")
assert decision["before_sha256"] == sha(raw(INTAKE+"public-contract-before-wording.json"))
assert decision["after_sha256"] == sha(raw(LAB+"public-contract-v1.json"))
for name in second["unchanged_payload_files"]:
    assert raw(V1+"prepared/"+name) == raw(V2+"prepared/"+name)
assert len(second["unchanged_payload_files"]) == 8
manifest = obj(V2+"prepared/manifest.json")
for row in manifest["files"]:
    data = raw(V2+"prepared/"+row["path"])
    assert sha(data) == row["sha256"] and len(data) == row["bytes"]
for name, digest in manifest["sources"].items():
    assert sha(raw(LAB+name)) == digest
audit = obj(V2+"independent.json")
assert audit["passed"] and audit["rows"] == 1680
assert audit["tokenized_manifest_sha256"] == sha(raw(V2+"prepared/manifest.json"))
assert audit["statistics"]["new-train.jsonl"]["total_targets"] == 8776
assert max(r["max_input_tokens"] for r in audit["statistics"].values()) == 137
assert max(r["max_prompt_tokens"] for r in audit["statistics"].values()) == 127
counter = obj(INTAKE+"unequal-rank-gradients.json")
assert counter["passed"] and counter["rank_target_counts"] == [20, 16] and counter["global_targets"] == 36
assert counter["optimizer_steps"] == 0 and counter["backward_calls"] == 5
for row in obj(INTAKE+"unequal-rank-inputs.json"):
    assert sha(raw(row["path"])) == row["sha256"]
source_manifest = obj("research/manifests/capability-project-public-runtime-v1.json")
assert len(source_manifest["files"]) == 8 and not source_manifest["model_weights_downloaded"]
for row in source_manifest["files"]:
    assert len(raw(row["path"])) == row["bytes"] and sha(raw(row["path"])) == row["sha256"]
    subprocess.run(["git", "check-ignore", "-q", row["path"]], cwd=ROOT, check=True)
assert not (ROOT/".references/capability-project-public-v1/tokenizer/model.safetensors").exists()
installed = []
for filename, installed_path in [
    ("modeling_qwen3.py", ".venv-dense/Lib/site-packages/transformers/models/qwen3/modeling_qwen3.py"),
    ("tokenization_utils_base.py", ".venv-dense/Lib/site-packages/transformers/tokenization_utils_base.py"),
    ("chat_template_utils.py", ".venv-dense/Lib/site-packages/transformers/utils/chat_template_utils.py"),
]:
    fixed = ".references/capability-project-public-v1/"+filename
    assert sha(raw(fixed)) == sha(raw(installed_path))
    installed.append({"fixed_source": identity(fixed), "installed_path": installed_path,
                      "installed_bytes_match_fixed_tag": True, "full_manual_read_claimed": False})
new_json(INTAKE+"installed-source-identities.json", installed)
for row in obj("research/capability-project-cpu-acceptance-v1.json")["files"]:
    path = row["path"]
    if path in ["HANDOFF.md", "research/curriculum-independent-research.md", "research/implementation-log.md"]:
        continue
    if path == LAB+"README.md":
        assert sha(raw(INTAKE+"README-before-public.md")) == row["sha256"]
    else:
        assert sha(raw(path)) == row["sha256"], path
assert git("diff", "--name-only", PARENT, "--", "docs", "labs/121-small-lm-project") == b""
new_json(INTAKE+"stage-scope.json", {
    "passed": True, "production_source_author_readback": ["72243c public_protocol/model/steps", "139cb4 complete PUBLIC-FOUNDATIONS"],
    "real_tokenizer_examples": 1680, "full_model_meta_only": True,
    "full_meta_unique_parameters": 596049920, "full_meta_lora_parameters": 5046272,
    "full_meta_target_modules": 196,
    "random_tiny_model_parameters": 22720, "random_tiny_lora_parameters": 8192,
    "nine_check_backward_calls_from_executed_code": 35, "additional_counterexample_backward_calls": 5,
    "optimizer_updates": 0, "full_pretrained_forward": False, "real_collective": False,
    "completed": ["fixed tokenizer/byte vocabulary", "single-turn answer boundaries", "1680 tokenized examples",
                  "original ordinary-Linear LoRA", "single-rank backward helper", "global-order and rank arithmetic"],
    "still_required": ["complete single/multi-GPU training CLI", "complete model/Adam/per-rank RNG resume",
                       "resource/event records", "development LR/step selection", "confirmation CLI and identity gate",
                       "project report", "complete1708 chapter/exercises/interactions/package/site acceptance"],
    "all_commands_terminal": True, "terminal_evidence": ["0ab3c9 import smoke", "1ef42a acquisition", "b468e3 first batch",
                                                        "4f66d5 unequal-rank counterexample", "55e500 corrected-metadata batch"],
})
marker = "下方保留历史迁移记录。".encode()
tail = raw("HANDOFF.md").split(marker, 1)[1]
assert len(tail) == 12558 and sha(tail) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"
note = f"""# Lab122公开模型前置实现接收

2026-10-21，父{PARENT}，Goal active。上一轮progress：CPU148更新、1120生成及审计已私有同步。685e58确认干净树、当前断点和已有环境。本轮推进公开模型输入/LoRA/更新分母的必要前置实现，不是完整研究训练入口或1708正式验收。

## 版本与源材料

实际环境为Transformers4.57.3/tokenizers0.22.1/Torch2.9.1+cpu，未检测到PEFT。公开依赖草案4.57.1/PEFT0.17.1改为现有4.57.3与原创LoRA；最初contract不改，补充合同记录变化，发生在任何公开预训练效果评分前。数据/模型提交/seed/LR/rank/alpha/模块/预算保持，但实现环境变更，不能混作相同实验。没有依赖安装。

1ef42a获取8份11709195B小来源，其中实际tokenizer11422654B/SHA aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4；config等为原固定提交副本，另有v4.57.3模板/模型源码。全部.references忽略。9138b2实际读模板编码/控制符与Qwen forward/loss指定段，primary-v1记录定位；没有新论文/Datawhale全文信用。139cb4及最终核对确认三个已安装源码文件与固定tag原件字节一致，不据此声称全文读过所有源码。

2a3968初次一行探针只发生字符串解析错误，未运行tokenizer；2b0213成功核固定前缀与EOS/换行。0ab3c9仅构造随机小Qwen核导入；没有预训练权重下载、加载或真实模型效果输出。

## 输入、词表与标签

public_protocol_v1.py固定四文件身份，local_files_only/trust_remote_code=False。全部1680题先核非思考生成前缀是完成对话的精确token前缀，去掉im_end之后的一个换行，只对答案与im_end监督，忽略角色/空think前缀；外部只shift一次，不给model传labels再shift。协议token嵌入消息、空答案、超长整条拒绝。

原BPE151643、附加后151669、输出151936，267输出位置无词条映射。ByteVocabulary逆ByteLevel回原字节，严格UTF-8；新增协议/未映射ID原样留存，不通过skip_special_tokens或替换字符修饰。非法ID/UTF-8仅构造边界检查，不是假装模型真实生成。

75fcd6/b468e3首轮九检查/准备/独立重建/已有目录拒绝退出0/0/0/1；b85831读9 tests/OK和两空stderr。1680题新800/200/200与旧320/80/80，全部逐题对上独立字面模板/标签；独立程序不用生产协议函数，仍复用tokenizers后端。最长输入137、提示127。新训练完整一遍7976正文+800EOS=8776目标，三遍26328是预算，不是已训练呈现。

## 算式与真实检查范围

public_model_v1.py实现普通Linear低秩增量，完整meta模型核596049920唯一参数、共享embedding对象、196模块、5046272 LoRA参数；没有分配完整权重值或完整模型forward。实际22720参数随机小Qwen核零B函数相同、A首梯度零/B非零、冻结参数无梯度、单进程全局分母，adapter8192参数。public_steps_v1.py提供固定全局16题分片、有效目标归一化、DDP平均修正与no_sync范围、全局乱序游标。

首轮九检查含35次构造输入backward，无optimizer.step；其中两模拟rank目标恰好19/19，不能单独证明不等rank计数场景。4f66d5另构造20/16、全局36目标，5次backward，正确权重聚合最大误差{counter['correct_ddp_average_adjusted_max_gradient_error']:.10g}，错误局部均值平均差{counter['incorrect_mean_of_rank_means_max_gradient_error']:.10g}。均为单CPU进程模拟，无真实NCCL/DDP/CUDA，没有修改生产算法或重跑旧CPU参考。

## 真实修正与当前清单

初稿补充合同有scientific_conditions_changed:false这个过宽标签。55e500保留原JSON后，改成明确的数据/模型提交/超参不变、软件环境变化与非PEFT格式。v2实际prepare、independent和已有目录拒绝退出0/0/1；八个payload与v1逐字节相同，唯一manifest差异为补充合同源SHA。数值算法/超参没有变，九检查保留原执行，不声称重新跑过。

当前tokenized manifest `{audit['tokenized_manifest_sha256']}`，路径results/public-foundations-v2/prepared。旧合同snapshot兑现v1 before-execution原身份，所有旧运行保留。72243c完整作者读回三核心源码，139cb4完整读PUBLIC-FOUNDATIONS；README更新并保存旧字节。不是新的独立代理审阅。

## 直接下一步

使用当前v2清单与三个核心模块，实现public_train/evaluate/select的完整单/多GPU研究入口。必须包含各rank初始化与身份检查、真正的DDP no_sync和全局目标分母、rank0非DDP验证/其他rank同步、每rank RNG及共同model/Adam/order/history完整恢复、失败留档和资源记录；模型权重只读用户另行准备的本地固定文件。

开发选择按初始合同两方法各两LR×三seed、0/50/100/150步，先检查旧任务/不足判断门槛，再选共同LR/step；无合格候选不进确认，0步不算参数更新收益。确认前冻结权重、数据、代码与选择历史。大权重/研究运行使用已有忽略路径labs/data/downloads与labs/runs；小证据另导出。不要以重复本批分词/meta或CPU148步/1120生成为替代。完整预训练加载、GPU通信与研究效果均未实际执行，不默认下载权重或产生云GPU费用。

之后综合项目报告、完整1708正文/推导/练习答案/交互/读者包及正式站验收。正式仍260+7，无1708占位、build/browser/新代理/费用/公开站，所有命令终止无待poll。1709—1710/家族/原文/Datawhale/全书完整公开保持；B听核沿用，短窗/词时间/TTS/Inter/大chunk另核，首LF/历史12558B/课程前缀/日志追加/旧1607保持，持续私有同步。
"""
with (ROOT/NOTE).open("xb") as f:
    f.write(note.encode())


def prepend(path, text):
    b = raw(path); index = b.index(b"\n")+1
    (ROOT/path).write_bytes(b[:index]+b"\n"+text.encode()+b[index:])


prepend("HANDOFF.md", f"""> **最新续作定位（Lab122公开模型前置实现）**：2026-10-21，Goal active，父7a8055c1。固定Qwen tokenizer11.4MB已SHA核；全部1680题非思考模板/答案边界/标签独立重建通过，当前public-foundations-v2清单{audit['tokenized_manifest_sha256']}。完整meta形状596049920/LoRA5046272、196模块及随机小Qwen梯度检查通过，正式仍260+7。见research/reading/capability-project-public-intake-v1.md与public-foundations-acceptance-v1.json。
>
> **实际范围与修正**：九前置检查/首轮准备/独立/拒绝0/0/0/1；20/16目标额外反例正确梯度差5.96e-8、错误均值差0.02823，无真实collective/optimizer。依赖草案改现有Transformers4.57.3与原创LoRA，不安装PEFT、不混同保存格式；补充合同初稿“科学条件不变”过宽字段已留旧并更正，v2八payload同字节仅manifest合同SHA变。代码/超参/旧数据与CPU结果不改。
>
> **直接下一步**：用public_protocol/model/steps及当前v2准备数据，实现完整public_train/evaluate/select单多GPU入口、per-rank RNG/共同model-Adam-order恢复、rank0非DDP验证同步、资源/失败留档、开发共同LR/step和确认冻结。大权重/运行放现有ignored labs/data/downloads、labs/runs，默认不下载权重/不花云费。之后1708完整报告/正文/练习/交互/包/站点验收；不要重复分词/meta或CPU148步/1120生成。
>
> **边界**：未加载预训练Qwen或完整模型forward，无真实DDP/NCCL/CUDA/研究优化，无新全文阅读信用/代理/依赖安装/费用/公开站，无build/browser，命令均终止无待poll。1709—1710/家族/原文/Datawhale/全书完整公开保持；B听核沿用，短窗/词时间/TTS/Inter/大chunk另核。持续私有同步，首LF/历史12558B/课程前缀/日志追加/旧1607保持。
>

""")
prepend("research/curriculum-independent-research.md", """> **1708公开模型前置进展**：2026-10-21，父7a8055c1。固定tokenizer、1680题模板/标签与独立重建、完整meta形状/原创LoRA、小型随机Qwen和全局分母核查已完成；九检查加20/16反例，无公开权重/GPU/优化效果。补充合同措辞修正前后与v1/v2保留，当前v2仅manifest身份变。见reading/capability-project-public-intake-v1.md，直接完整public_train/evaluate/select、恢复/资源/开发确认，再完整1708及正式验收；仍260+7，其余范围保持。

""")
with (ROOT/"research/implementation-log.md").open("ab") as f:
    f.write("""
## 2026-10-21 — Lab122固定Qwen tokenizer、标签与LoRA/全局分母前置实现

父7a8055c1，上一轮/本轮progress。685e58核干净树与已有4.57.3/tokenizers0.22.1/Torch2.9.1环境，草案4.57.1/PEFT改原创普通Linear LoRA，不改原contract/数据/预算且在任何公开效果前声明。1ef42a八来源11709195B含实际tokenizer11422654B/SHAaeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4，无权重；9138b2读固定模板/forward指定段，无新全文信用。2a3968引号语法失败不算模型失败，2b0213实际核前缀/空think/EOS换行，0ab3c9只随机小对象导入检查。

75fcd6/b468e3九检查、准备、独立重建和已有目录拒绝0/0/0/1；b85831读9 tests/OK与两空stderr，1680题完整核对，最大输入137、提示127，新训练7976正文+800EOS。完整meta596049920参数、196LoRA模块/5046272参数，tiny22720/adapter8192做CPU梯度（35构造backward、零step）；不是完整模型或通信。4f66d5补原两rank19/19样例未覆盖的20/16情况，正确maxgrad5.96e-8，错误均值0.02823，5构造backward、零step。全局更新计算核心完成，完整trainer/evaluator/selector/恢复仍待接入。

初稿补充合同scientific_conditions_changed:false过宽，55e500留原字节并改成数据超参未变/软件环境变化；v2真实prepare/independent/拒绝0/0/1，八payload同字节，仅manifest源SHA变，当前d0c014a7bec1f7bc6cc8e24e660c0fb983f5ea7b8a478f155d5165ddfcac4f90。旧检查/源与运行保留。72243c三核心完整作者读回，139cb4完整PUBLIC说明和installed model源匹配固定tag，README留旧后更新。无预训练模型权重/真实GPU或DDP/依赖安装/新代理/费用/公开站，无build/browser，命令终止。直接完整公开单多GPU入口、状态恢复、资源留档、开发共同LR/step与确认冻结，再完整1708；不重跑本批或CPU参考。正式260+7，全目标/B分项/Inter大chunk/历史前缀追加与旧1607保持，持续私有push，Goal active。
""".encode())
assert raw("HANDOFF.md").split(marker, 1)[1] == tail
for p in ["HANDOFF.md", "research/curriculum-independent-research.md"]:
    old = git("show", PARENT+":"+p)
    assert raw(p).endswith(old[old.index(b"\n")+1:])
assert raw("research/implementation-log.md").startswith(git("show", PARENT+":research/implementation-log.md"))
paths = set()
for args in [("diff", "--name-only", "-z"), ("ls-files", "--others", "--exclude-standard", "-z")]:
    paths.update(p for p in git(*args).decode().split("\0") if p)
assert all(p == "HANDOFF.md" or p.startswith(("research/", LAB)) for p in paths)
assert all("1607" not in p and "__pycache__" not in p and ".references" not in p for p in paths)
new_json(DEST, {
    "parent": PARENT, "scope": "public-model foundations only; full training/evaluation/selection integration still required",
    "goal_status": "active", "formal_content": 260, "navigation": 7,
    "foundation_tests": 9, "tokenized_examples": 1680, "current_manifest_sha256": audit["tokenized_manifest_sha256"],
    "payload_files_identical_across_wording_change": 8,
    "unequal_rank_counterexample": counter, "pretrained_weights_downloaded": False,
    "pretrained_model_executed": False, "optimizer_updates": 0, "real_collective_executed": False,
    "new_paper_or_datawhale_full_reads": 0,
    "history_suffix_bytes": len(tail), "history_suffix_sha256": sha(tail),
    "files": [identity(p) for p in sorted(paths)],
})
print(json.dumps({"files_before_receipt": len(paths), "tokenized_examples": 1680,
                  "foundation_tests": 9, "goal": "active"}))
