"""Record honest C source reading, design acceptance and the next D handoff."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def ident(path):
    b = (ROOT / path).read_bytes()
    return {"path": path, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def new_json(path, value):
    p = ROOT / path
    assert not p.exists()
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n", encoding="utf8", newline="\n")


def prepend(path, text):
    p = ROOT / path
    b = p.read_bytes(); n = b.index(b"\n")+1
    p.write_bytes(b[:n]+("\n"+text+"\n").encode("utf8")+b[n:])


def main():
    receipt = "research/flow-c-design-acceptance-v1.json"
    assert not (ROOT / receipt).exists()
    parent = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()
    prior_path = "research/flow-b-design-acceptance-v1.json"
    prior = read(prior_path)
    candidate = prior["candidate"]
    assert ident(candidate["path"]) == candidate
    for name in ("c-interfaces-v1", "c-design-check-v1", "c-dtype-probe-v1"):
        assert read("labs/111-flow-matching/results/"+name+".json")["passed"]
    marker = "下方保留历史迁移记录。".encode("utf8")
    history = (ROOT / "HANDOFF.md").read_bytes().split(marker, 1)[1]
    assert {"bytes": len(history), "sha256": hashlib.sha256(history).hexdigest()} == prior["handoff_history"]
    bases = ".references/multimodal-flow/c-sources-v1/"
    details = [
        ("sd3-ref/other_impls.py", ["1140da", "4d1e27", "9ef090"], "per-word tokenization; CLIP pad-only not truncation; L/G pooled projection differs; T5 min77 and unmasked padding; K sqrt cancels SDPA scale"),
        ("rf/run_lib.py", ["98e00e", "d79a2f"], "unused dataset construction before sampling; full batch overgeneration; unsorted glob changes trimmed IDs; shared TF/JAX dependencies"),
        ("rf/evaluation.py", ["9ef090"], "CIFAR uses TFHub eval/inception/1; [-1,1] preprocessing; reference pool_3 full rows; JAX device discovery affects TF device routing"),
        ("rf/datasets.py", ["fb62c8"], "download_and_prepare invoked by dataset creation; random flip only non-eval; eval still shuffles and drops remainder; Linux resource module"),
        ("rf/models/utils.py", ["2ca756"], "create_model DataParallel wrapper; get_model_fn toggles eval; RF sampler uses direct velocity rather than get_score_fn unsupported fallback"),
        ("rf/models/ema.py", ["2ca756"], "adaptive decay uses num_updates; shadow_params ordered list; zip copy has no complete coverage assertion"),
        ("rf/models/ncsnpp.py", ["32c946"], "positional time lookup t*999; time conditioning not class conditioning; BigGAN down/up blocks and skip list; dependencies layers/layerspp not fully read")]
    records = []
    for path, tool_ids, observation in details:
        p = bases+path
        records.append({**ident(p), "status": "full_text_read", "lines": len((ROOT / p).read_text(encoding="utf8").splitlines()), "tools": tool_ids, "observation": observation})
    assert sum(r["lines"] for r in records) == 1950
    for short, note in (("clip", "research-purpose card; English and class-taxonomy limits; card text does not complete packaged-encoder license verification"),
                        ("t5", "v1.1 GEGLU/C4/dropout changes; card Apache2 declaration; linked model image not viewed")):
        p = f".references/multimodal-flow/c-dependencies-v1/{short}-tokenizer/README.md"
        records.append({**ident(p), "status": "full_text_only", "lines": len((ROOT / p).read_text(encoding="utf8").splitlines()), "tools": ["7f9818"], "observation": note, "linked_images_viewed": False})
    metric = ".references/multimodal-flow/c-dependencies-v1/tfgan/tensorflow_gan/python/eval/classifier_metrics.py"
    ranges = [[1,101],[161,224],[302,381],[400,440],[689,795],[978,1170]]
    ledger = {"created_at": datetime.now(timezone.utc).isoformat(), "new_full_code_files": 7, "new_full_code_lines": 1950,
        "records": records, "partial": [{**ident(metric), "status": "selected_ranges_read", "ranges": ranges,
                      "read_lines": sum(b-a+1 for a,b in ranges), "total_lines": 1170, "tool": "b90931",
                      "observation": "classifier execution helper; global IS; FP64 unbiased covariance/SVD FID; polynomial KID equalized blocks/default input dtype/order and one-block NaN stderr"}],
        "duplicates": [{"path": bases+"rf/utils.py", "same_as": ".references/multimodal-flow/rf-guide-v1/rf-repo/ImageGeneration/utils.py",
                        "exact_identity_checked": True, "new_reading_credit": False}],
        "public_model_card": {"url": "https://huggingface.co/stabilityai/stable-diffusion-3-medium", "tools": ["turn843view0"],
                              "scope": "public visible card text, not fixed raw README/license or images", "observation": "Medium release, separate encoders, packaging and own terms; published data claims not independent evidence"},
        "access_failures": read("research/manifests/multimodal-flow-c-sources-v1.json")["unavailable"],
        "runlib_correction": "06001a correct run_lib.py from main.py import; original guessed path404 retained",
        "tokenizer_assets": {"downloaded": True, "not_tutorial_full_reading": True, "real_CLIP_executed": True, "real_T5_executed": False},
        "context7": "resolve completed; targeted query returned no matching documentation; no resulting reading credit",
        "tokenizer_HTML": "acquired only; local term search did not find local_files_only; not complete interface read",
        "dtype_followup": {"source_reads": ["65b48f", "bef9c5"], "run": "b12bec", "readback": "2927ef",
                           "observation": "FP16 core weights/input with FP32 denoised/state; original s_in stays initial dtype and must be checkpointed; timestep multiply precedes float cast"},
        "new_paper_pages": 0, "new_Datawhale_credit": False, "all_model_weights_and_image_data_unread": True,
        "still_unread": ["RF layers/layerspp and other model dependencies", "TFGAN remaining584 lines and full dependencies", "SD3 fixed LICENSE.md and text_encoders README", "T5 referenced image", "all learned checkpoint tensor bodies"]}
    new_json("research/reading/multimodal-flow-c-sources-v1-ledger.json", ledger)
    specs = ["C_SPEC_V1.md", "C_NUMERIC_DETAILS_V1.md", "c-sources-v1.json", "c-prompts-v1.json", "c-plan-v1.json", "c-contract-v1.json"]
    new_json("labs/111-flow-matching/c-adopted-v1.json", {"status": "complete_C_design_not_model_execution",
        "specifications": [ident("labs/111-flow-matching/"+p) for p in specs],
        "precedence": "C_NUMERIC_DETAILS supplements C_SPEC including exact dtype/resume state and one process_out; original contract bytes retained",
        "evidence": [ident("labs/111-flow-matching/results/"+p+".json") for p in ("c-interfaces-v1", "c-design-check-v1", "c-dtype-probe-v1")],
        "planned_jobs": 175, "D_complete": False, "runtime_gate_evidence": None, "actual_model_results": None})
    new_json("research/reading/multimodal-flow-c-author-review-v1.json", {
        "review_type": "author_review_not_independent", "parent": parent,
        "spec_read_tools": ["41aa20", "71265f", "2927ef"], "numeric_followup": "timestep multiplication/cast order corrected to exact source after readback",
        "design_checked": "84bb2a", "design_result_readback": "f7831b", "interface_run": "30dfd7/870201", "interface_readback": "bc1d54",
        "dtype_run": "b12bec", "dtype_readback": "2927ef", "C_adopted": ident("labs/111-flow-matching/c-adopted-v1.json"),
        "finding_actions": ["independent weight/schema/terms gates", "record H glob order vs P slot order", "full50K IS vs equalized-block KID",
                            "CLIP length gate and T5 incomplete credit", "save original s_in dtype for resume", "single process_out before VAE"],
        "toy_only_limits": ["no actual T5 tokenizer", "loader fixture does not prove pretrained load", "size fixture only demonstrates floor collision, not a zero-size validator",
                            "CPU dtype helper is not real CUDA/autocast verification"],
        "candidate_relevant_excerpt_review": "41aa20: chapter already limits154 context to paper77-position protocol; no contradictory universal length claim, body unchanged",
        "formal_site_or_new_independent_review": False, "new_Datawhale_reading_credit": False,
        "remaining": ["D cross-device/distributed/AMP/resource/restore profiles and gates", "chapter7-8, six answers, interactions, formal integration", "all model execution results"]})

    readme = ROOT / "labs/111-flow-matching/README.md"
    b = readme.read_bytes()
    old = "C/D设计、完整教学入口、模型训练与正式网页仍未完成。".encode()
    assert b.count(old) == 1
    b = b.replace(old, "C复现设计也已冻结，新增8项接口、11项设计与1项精度核对通过；D设计、完整教学入口、模型训练与正式网页仍未完成。".encode(), 1)
    oldrow = "| C | 原论文、后续Guide、RF与SD3实现各实际规定了什么 | FM/RF/SD3所选版本全文、Guide累计23页、指定源码已读；部分求解与包装函数有限执行；完整权重/评测复现设计仍待 |".encode()
    newrow = "| C | 原论文、后续Guide、RF与SD3实现各实际规定了什么 | 六个RF发布权重与SD3 Medium的175作业完整设计冻结；20项有限核对通过；真实权重、生成、评分、人工审查均未运行 |".encode()
    assert b.count(oldrow) == 1
    b = b.replace(oldrow, newrow, 1)
    b = b.replace("C/D及实际前向/梯度/恢复门槛尚待".encode(), "D及实际前向/梯度/恢复门槛尚待".encode(), 1)
    addition = """## C：作者权重、实际输入与评测分开锁定

采用[c-adopted-v1.json](c-adopted-v1.json)、[C主规格](C_SPEC_V1.md)与[数值细则](C_NUMERIC_DETAILS_V1.md)，配合[来源](c-sources-v1.json)、[8条固定提示](c-prompts-v1.json)、[175作业图](c-plan-v1.json)。RF有原采样/截取行为H与按ID配对P；SD3有原50步入口H及9种P对照，含28 NFE的Euler/中点比较。全量统计、固定提示审查和恢复分别设计，不把它们混成一个分数。

实际运行仅为[8项接口核对](results/c-interfaces-v1.json)、[11项设计核对](results/c-design-check-v1.json)及[1项类型探针](results/c-dtype-probe-v1.json)。真实CLIP分词已执行，T5仅以假分词器核包装长度规则；小参数加载器与无参数替身core不是预训练模型。源码显示并经类型探针核到FP16初态随后升FP32，而s_in保留原dtype；恢复要同时保存它。process_out本身完成一次缩放，之后直接VAE解码。

六个RF权重、SD3权重和Inception均未下载；RF参考特征实际M未知，SD3固定许可全文与文件访问条件仍是运行门槛。来源/分词资产只在忽略目录保存，正文信用见[C阅读记录](../../research/reading/multimodal-flow-c-sources-v1.md)。所有175项仍not_started/null，D资源档案尚未完成，无默认训练或模型生成。

"""
    anchor = "## 当前计划与未完成项".encode()
    readme.write_bytes(b.replace(anchor, addition.encode()+anchor, 1))
    progress = "> 2026-10-18 Lab111 C：七个新增源码1950行全读，TF-GAN所选586/1170行与两tokenizer卡文字；六RF权重+SD3 Medium共175作业设计冻结。8接口+11设计+1类型探针通过，模型/权重/GPU/真实评分为0；全not_started/null。采用C主规格+数值细则及c-adopted-v1.json，精度/恢复必须保留原s_in。接收flow-c-design-acceptance-v1.json；下一步D完整资源/AMP/分布式/恢复，再第7—8节/六题/交互/正式验收。候选与239+7不变。\n>\n"
    prepend("research/curriculum-multimodal.md", progress)
    prepend("research/reading/multimodal-flow-intake-v1.md", progress)
    handoff = f"""> **最新续作定位（2026-10-18，Lab111 C来源与完整设计）**：Goal active。父{parent}，f2077d本轮开始洁净；上一轮与本轮均progress。接收research/flow-c-design-acceptance-v1.json。完整首版未完成，继续私有备份。
>
> **下一步直接D完整设计**：读labs/111-flow-matching/c-adopted-v1.json、C_SPEC_V1.md、C_NUMERIC_DETAILS_V1.md及B采用清单。补CPU/单GPU/多GPU、全局配对/累积归约、AMP/EMA/失败步、整批自适应求解、条件缓存/卸载、资源测量/预算、完整恢复与B/C跨D门槛。然后第7—8节、六答案/交互/正式1615。禁止把设计元数据当训练或图像结果，不默认下载权重/图集/完整生成或云GPU。
>
> **C本轮**：新七源码1950行全读（SD3other492、RF六文1458），TFGAN2.0.0只读586/1170行，两tokenizer README文字已读/T5图未看。RF utils重复29行不加信用。具体范围reading/multimodal-flow-c-sources-v1-ledger.json；源/tokenizer/wheel只.references不提交。公共SD3卡文本已读，固定raw README/请求LICENSE/text_encoders文401、实际许可名LICENSE.md全文未读，未接受条件；API可见revision19b7f516和发布LFS SHA，不是已下载。RF正确run_lib.py由main导入定位；初始错误路径404保留。
>
> 175C作业：20门槛、RF48diag/12细参考/12比较/18H全量/15P全量/33指标/1恢复；SD3 1H/9P/1decode审计/1恢复/1人工；3汇总。全not_started/null/runtimefalse，D绑定null。RF计划1,661,584路径、1,650,000评分图；固定NFE小计18180批调用/2129568分支样本，RK45总计未知。SD3主160图+恢复4图、人工320条尚未派发。
>
> **实际有限检查**：870201/session40310 exit0接口8项，bc1d54全部检查紧凑读回；真实CLIP，假T5/小参数loader，非模型。84bb2a设计11项，f7831b全读。b12bec类型探针1项，2927ef全读：3次无参数core、6分支；CPU仅去采样CUDA autocast，非真CUDA验收。FP16初态→FP32后续state，固定s_in仍FP16，模型时间先该dtype乘1000后.float。恢复必须保留s_in，不能从FP32中途x重建。process_out自身就是一次z/1.5305+.0609，之后直接decode，避免主规格一句话误读成两次。细则为采用规范；旧A/B均不重跑。
>
> **保持**：候选1615六节96小节86954B/SHA02ef45601b7b647046675f9c9267a43a4cf8d067a482f23a7d2ed0dae4d11c34；查154相关原文已限定论文77协议，无需改正文。正式1615不存在，239+7，无本轮build/browser/新代理/新Datawhale。B1249作业及27材料设计检查、A41项和FP64失败保持。获取session76235已80a03c终结，环境查询45528已6c3c8c终结，当前无活会话待poll。历史12558B保持；全书验收后公开。
>
"""
    prepend("HANDOFF.md", handoff)
    p = ROOT / "HANDOFF.md"; raw = p.read_bytes(); pre, hist = raw.split(marker, 1)
    pre = pre.replace("最新续作定位（2026-10-18，Lab111 B材料与完整设计）".encode(), "此前续作定位（2026-10-18，Lab111 B材料与完整设计）".encode(), 1)
    p.write_bytes(pre+marker+hist); assert hist == history
    entry = f"""

## 2026-10-18：Lab111 C作者来源、权重复现设计与类型边界

父{parent}，f2077d本轮开始洁净；上一轮与本轮均progress。取得SD3 other_impls、RF运行/评测/数据/骨干/EMA等新源，七新全文1950行；TFGAN2.0.0只读586/1170行，两tokenizer卡仅文字。固定仓库树Git blob/发布wheel校验通过。初始猜错run_lib_rectified_flow.py404后由实际main导入改取run_lib.py；访问SD3 gated raw401保持，不接受条件不绕过。公开模型卡文字和API/LFS元数据分开，模型权重、图集、Inception未下载，词表机器资产不算教学通读。Context7未返回所需接口，文档HTML局部查找不给完整阅读信用。

870201接口8检查通过（真实本地CLIP、假T5、玩具加载器与源循环算术），bc1d54全部检查紧凑读回；84bb2a新C设计11检查通过，f7831b全部读回。补b12bec新CPU类型1探针通过、2927ef全读，3次无参数core/6分支，无CUDA验证：状态Half→Float，原s_in仍Half。C数值细则要求保存该恢复状态、乘1000后再.float、一次process_out、明确RF误差坐标/特征分块阈值。原A/B已过检查及失败不重跑。

完成C_SPEC_V1/C_NUMERIC_DETAILS及来源/提示/合同/175作业图，c-adopted-v1共同绑定。6RF权重H/P、33组全量三指标、固定SD3八提示/两seed/九P对照与恢复/人工分母齐全。RF计划路径1661584、评分1650000图，SD3主160+恢复4；RK45总调用保持未知，175作业全not_started/null/runtimefalse，D资源待。41aa20/71265f全文作者复读主规格，2927ef细则/结果读回及措辞修正；非独立审阅。

接收flow-c-design-acceptance-v1.json；下一轮D完整CPU至多GPU/AMP/归约/内存磁盘/恢复与跨B/C门槛，再第7—8节/六答案/交互/正式1615。候选六节/239+7/1614及旧Lab全保持，本轮无build/browser/新代理/新Datawhale信用。源码缓存与tokenizer/wheel不提交，原历史后缀12558B不动。持续私有commit/push，Goal active；完整首版验收后公开。
"""
    original_log = subprocess.check_output(["git", "show", parent+":research/implementation-log.md"])
    with (ROOT / "research/implementation-log.md").open("ab") as f: f.write(entry.encode("utf8"))
    assert (ROOT / "research/implementation-log.md").read_bytes().startswith(original_log)
    mutable = {"HANDOFF.md", "labs/111-flow-matching/README.md", "research/curriculum-multimodal.md", "research/reading/multimodal-flow-intake-v1.md", "research/implementation-log.md"}
    preserved = {r["path"]:r for r in prior["prior_bound_files_preserved"]+prior["files"]+[ident(prior_path)] if r["path"] not in mutable}
    for path,r in preserved.items(): assert ident(path) == r, path
    changed = subprocess.check_output(["git", "diff", "--name-only", "-z"]).split(b"\0")
    new = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard", "-z"]).split(b"\0")
    files = sorted({p.decode("utf8") for p in changed+new if p})
    assert all(p in mutable or p.startswith(("labs/111-flow-matching/", "research/acquire-flow-c-", "research/manifests/multimodal-flow-c-", "research/reading/multimodal-flow-c-", "research/record-flow-c-")) for p in files)
    new_json(receipt, {"created_at": datetime.now(timezone.utc).isoformat(), "parent": parent, "goal_status": "active",
        "previous_goal_turn_classification": "progress", "current_goal_turn_classification": "progress",
        "scope": "C author source/metadata reading and complete reproduction design, bounded source interfaces and dtype probe",
        "new_full_code_files": 7, "new_full_code_lines": 1950, "TFGAN_selected_lines": 586, "TFGAN_total_lines": 1170,
        "reading_ledger": ident("research/reading/multimodal-flow-c-sources-v1-ledger.json"),
        "author_review": ident("research/reading/multimodal-flow-c-author-review-v1.json"),
        "C_adopted": ident("labs/111-flow-matching/c-adopted-v1.json"), "plan_summary": read("labs/111-flow-matching/c-plan-v1.json")["summary"],
        "checks": {"interfaces": 8, "design": 11, "dtype": 1}, "model_weight_downloads": 0, "learned_model_runs": 0,
        "real_CLIP_tokenizer_executed": True, "real_T5_tokenizer_executed": False, "toy_parameters_created": True,
        "parameter_free_core_calls": 3, "optimizer_updates": 0, "GPU_used": False, "real_CUDA_autocast_verified": False,
        "candidate": candidate, "candidate_unchanged": True, "formal1615": False, "site_content_pages": 239, "site_navigation_pages": 7,
        "site_build_or_browser_rerun": False, "new_independent_review": False, "new_Datawhale_credit": False,
        "old_passed_checks_rerun": False, "public_release": False,
        "pending": ["D full device/AMP/distributed/resource/restore profiles and B/C cross-gates", "chapter7-8/six answers/widgets/formal1615", "remaining book/families/primary/Datawhale/public acceptance"],
        "handoff_history": prior["handoff_history"], "prior_bound_files_preserved": list(preserved.values()), "files": [ident(p) for p in files],
        "staged_validation": {"expected_files_with_receipt": len(files)+1, "require_index_exact_bytes": True}})
    print(json.dumps({"receipt": receipt, "files_with_receipt": len(files)+1, "prior_preserved": len(preserved), "C_jobs": 175, "actual_model_results": None}))


if __name__ == "__main__":
    main()
